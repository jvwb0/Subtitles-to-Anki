import numpy as np


class AudioConverter:
    """
    Converts raw PCM bytes (paInt16) from AudioCaptureLive into a Whisper-ready numpy array:
    - mono
    - float32 in range [-1..1]
    - 16kHz sample rate
    """

    TARGET_RATE = 16000

    @classmethod
    def pcm_chunk_to_mono_16k_int16(
        cls,
        data: bytes,
        src_rate: int,
        channels: int,
        remainder: bytes = b"",
    ) -> tuple[bytes, bytes]:
        """Downsample one raw int16 PCM chunk to 16 kHz mono int16 bytes.

        Uses exact block-averaging with a tiny carry-over remainder when
        `src_rate` is an integer multiple of 16 kHz (e.g., 48 kHz -> 3:1),
        avoiding float64 allocations and sample-count clock drift.
        """
        if src_rate == cls.TARGET_RATE and channels == 1:
            return data, b""

        raw = remainder + data if remainder else data
        if not raw:
            return b"", b""

        frame_bytes = channels * 2
        total_frames = len(raw) // frame_bytes
        if total_frames == 0:
            return b"", raw

        if src_rate % cls.TARGET_RATE == 0:
            factor = src_rate // cls.TARGET_RATE
            usable_frames = (total_frames // factor) * factor
            used_bytes = usable_frames * frame_bytes
            new_remainder = raw[used_bytes:]
            if usable_frames == 0:
                return b"", new_remainder

            samples = np.frombuffer(raw[:used_bytes], dtype=np.int16)
            grouped = samples.reshape(-1, factor * channels).astype(np.float32).mean(axis=1)
            mono_i16 = np.clip(np.rint(grouped), -32768, 32767).astype(np.int16)
            return mono_i16.tobytes(), new_remainder

        # Non-integer ratio (e.g. 44.1 kHz): convert and linearly resample.
        used_bytes = total_frames * frame_bytes
        new_remainder = raw[used_bytes:]
        samples = np.frombuffer(raw[:used_bytes], dtype=np.int16)
        if channels > 1:
            audio_f32 = samples.reshape(-1, channels).astype(np.float32).mean(axis=1) / 32768.0
        else:
            audio_f32 = samples.astype(np.float32) / 32768.0
        resampled = cls._resampleTo16k(audio_f32, src_rate)
        mono_i16 = np.clip(np.rint(resampled * 32767.0), -32768, 32767).astype(np.int16)
        return mono_i16.tobytes(), new_remainder

    @staticmethod
    def chunks_to_float_mono_16k(chunks: list[bytes], srcRate: int, channels: int) -> np.ndarray:
        if not chunks:
            return np.array([], dtype=np.float32)

        pcm_bytes = b"".join(chunks)
        if not pcm_bytes:
            return np.array([], dtype=np.float32)

        audio_int16 = np.frombuffer(pcm_bytes, dtype=np.int16)

        # Fast path: chunks already stored as 16 kHz mono int16
        if srcRate == AudioConverter.TARGET_RATE and channels == 1:
            return audio_int16.astype(np.float32) / 32768.0

        # stereo -> mono
        if channels > 1:
            audio_f32 = audio_int16.reshape(-1, channels).astype(np.float32).mean(axis=1) / 32768.0
        else:
            audio_f32 = audio_int16.astype(np.float32) / 32768.0

        # resample to 16000 if needed
        if srcRate != AudioConverter.TARGET_RATE:
            audio_f32 = AudioConverter._resampleTo16k(audio_f32, srcRate)

        return audio_f32

    @staticmethod
    def _resampleTo16k(audio: np.ndarray, srcRate: int) -> np.ndarray:
        # fast linear interpolation resample
        x_old = np.linspace(0, len(audio) / srcRate, num=len(audio), endpoint=False)
        n_new = int(len(audio) * 16000 / srcRate)
        x_new = np.linspace(0, len(audio) / srcRate, num=n_new, endpoint=False)
        return np.interp(x_new, x_old, audio).astype(np.float32)
