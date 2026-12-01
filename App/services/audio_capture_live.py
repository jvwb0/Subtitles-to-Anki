import io
import itertools
import threading
import time
import wave
from collections import deque

import pyaudiowpatch

from interfaces.audio_recorder import IAudioRecorder
from services.audio_conversion import AudioConverter
from utils.app_logger import get_logger

logger = get_logger(__name__)


class AudioCaptureLive(IAudioRecorder):
    """
    Live recording (loopback/mic) with capped 16 kHz mono in-memory ring buffer.

    RAM protection: downsamples 48 kHz stereo capture to 16 kHz mono int16 on
    ingest (~9.6 MB for 5 min vs ~57.6 MB raw) and caps at MAX_BUFFER_SECONDS.
    Crash protection: stream is stopped before threads join (prevents blocking read hang).
    """

    MAX_BUFFER_SECONDS = 300  # 5 minutes max in RAM
    TARGET_RATE = 16000
    TARGET_CHANNELS = 1

    def __init__(
        self,
        rate: int = 48000,
        channels: int = 2,
        chunk: int = 1024,
        device: int = 10,
        downsample_to_16k: bool = True,
    ):
        self.capture_rate = rate
        self.capture_channels = channels
        self.chunk = chunk
        self.device = device
        self._downsample = bool(
            downsample_to_16k and (rate != self.TARGET_RATE or channels != self.TARGET_CHANNELS)
        )
        # Format of chunks stored inside the ring buffer (read by consumers & WAV saver)
        self.rate = self.TARGET_RATE if self._downsample else rate
        self.channels = self.TARGET_CHANNELS if self._downsample else channels

        self.filename = None
        self.p = None
        self.stream = None

        self._max_chunks = int((self.MAX_BUFFER_SECONDS * self.capture_rate) / self.chunk)
        self._lock = threading.Lock()
        self._frames: deque[bytes] = deque(maxlen=self._max_chunks)
        self._ingest_remainder: bytes = b""
        # Chunks ever captured; unaffected by the 5-minute trim, so it is a stable clock/cursor.
        self.total_chunks = 0

    @property
    def frames(self) -> list[bytes]:
        with self._lock:
            return list(self._frames)

    @property
    def elapsed_sec(self) -> float:
        return (self.total_chunks * self.chunk) / self.capture_rate

    def start(self, filename: str | None = None):
        with self._lock:
            self._frames.clear()
            self._ingest_remainder = b""
            self.total_chunks = 0
        self.filename = filename or f"outputs/live_{int(time.time())}.wav"

        self.p = pyaudiowpatch.PyAudio()
        self.stream = self.p.open(
            format=pyaudiowpatch.paInt16,
            channels=self.capture_channels,
            rate=self.capture_rate,
            input=True,
            frames_per_buffer=self.chunk,
            input_device_index=self.device
        )

    def read_chunk(self) -> bytes:
        """
        Read one chunk from the stream.
        
        This is a BLOCKING call - if stream is stopped, it will raise an exception.
        """
        try:
            data = self.stream.read(self.chunk, exception_on_overflow=False)
            self.append_chunk(data)
            return data
        except Exception:
            # Expected during shutdown - stream.stop_stream() causes read() to fail
            return b""

    def append_chunk(self, data: bytes):
        """Store one captured chunk (downsampled to 16 kHz mono when enabled)."""
        with self._lock:
            if self._downsample:
                data, self._ingest_remainder = AudioConverter.pcm_chunk_to_mono_16k_int16(
                    data,
                    src_rate=self.capture_rate,
                    channels=self.capture_channels,
                    remainder=self._ingest_remainder,
                )
            self._frames.append(data)
            self.total_chunks += 1

    def get_recent_chunks(self, seconds: float) -> list[bytes]:
        """Returns stored PCM chunks (bytes) for the last N seconds in O(k) time."""
        if seconds <= 0:
            return []

        chunks_needed = int((seconds * self.capture_rate) / self.chunk)
        if chunks_needed <= 0:
            return []

        with self._lock:
            return self._tail_chunks_locked(chunks_needed)

    def chunks_since(self, cursor: int) -> tuple[list[bytes], int]:
        """Chunks captured after absolute index `cursor`, and the new cursor.

        If the wanted chunks were already trimmed, resumes from the oldest one kept.
        """
        with self._lock:
            total = self.total_chunks
            wanted = total - cursor
            if wanted <= 0:
                return [], total
            return self._tail_chunks_locked(wanted), total

    def extract_wav_clip(
        self,
        start_sec: float,
        end_sec: float,
        pad_sec: float = 0.15,
    ) -> bytes | None:
        """Extract an in-memory 16-bit WAV clip for [start_sec - pad, end_sec + pad].

        Returns None if the requested span has expired from the 5-min ring buffer
        or is empty.
        """
        if end_sec <= start_sec:
            return None

        req_start = max(0.0, start_sec - max(0.0, pad_sec))
        req_end = end_sec + max(0.0, pad_sec)

        with self._lock:
            n_kept = len(self._frames)
            if n_kept == 0:
                return None
            chunk_sec = self.chunk / self.capture_rate
            buf_end_sec = self.total_chunks * chunk_sec
            buf_start_sec = max(0.0, (self.total_chunks - n_kept) * chunk_sec)

            clip_start = max(req_start, buf_start_sec)
            clip_end = min(req_end, buf_end_sec)
            if clip_end <= clip_start:
                return None

            first_idx = max(0, int((clip_start - buf_start_sec) / chunk_sec))
            last_idx = min(n_kept, int((clip_end - buf_start_sec) / chunk_sec) + 1)
            if last_idx <= first_idx:
                return None

            # Slice from the right in O(n_kept - first_idx)
            tail = self._tail_chunks_locked(n_kept - first_idx)
            selected = tail[: last_idx - first_idx]
            slice_origin_sec = buf_start_sec + first_idx * chunk_sec
            rate = self.rate
            channels = self.channels

        pcm = b"".join(selected)
        if not pcm:
            return None

        frame_bytes = channels * 2
        total_frames = len(pcm) // frame_bytes
        s_frame = max(0, int((clip_start - slice_origin_sec) * rate))
        e_frame = min(total_frames, int((clip_end - slice_origin_sec) * rate))
        if e_frame <= s_frame:
            return None

        trimmed = pcm[s_frame * frame_bytes : e_frame * frame_bytes]
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(trimmed)
        return buf.getvalue()

    def _tail_chunks_locked(self, count: int) -> list[bytes]:
        """Return up to the last `count` chunks in O(count) without copying the whole deque."""
        n = len(self._frames)
        if count <= 0 or n == 0:
            return []
        if count >= n:
            return list(self._frames)
        out = list(itertools.islice(reversed(self._frames), count))
        out.reverse()
        return out

    def cleanup_and_save(self, save_wav: bool = True) -> str | None:
        """
        Cleanup resources and optionally save WAV.
        
        Called AFTER threads have joined (stream should already be stopped).
        
        Returns WAV filename if saved, None otherwise.
        """
        # Close stream if not already closed
        if self.stream is not None:
            try:
                if hasattr(self.stream, '_is_running') and self.stream._is_running:
                    self.stream.stop_stream()
                self.stream.close()
            except Exception as e:
                logger.warning("Error closing audio stream: %s", e)
            finally:
                self.stream = None

        # Terminate PyAudio
        if self.p is not None:
            try:
                self.p.terminate()
            except Exception as e:
                logger.warning("Error terminating PyAudio: %s", e)
            finally:
                self.p = None

        # Save WAV if requested
        frames = self.frames
        if not save_wav or not frames:
            return None

        try:
            with wave.open(self.filename, "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.rate)
                wf.writeframes(b"".join(frames))
            return self.filename
        except Exception:
            logger.exception("Error saving WAV to %s", self.filename)
            return None