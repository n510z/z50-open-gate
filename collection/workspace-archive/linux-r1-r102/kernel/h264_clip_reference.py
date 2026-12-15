"""Independent FFmpeg decode and LCD-plane reference for the verified UHD fixture."""
import hashlib


def clip_digest(stream, reference):
    import av
    import numpy as np

    digest = hashlib.sha256()
    frames = reference["output_frames"]
    count = 0
    with av.open(str(stream), format="h264") as container:
        for frame in container.decode(video=0):
            if count == len(frames):
                break
            if frame.format.name not in ("yuv420p", "yuvj420p") or (frame.width, frame.height) != (3840, 2160):
                raise ValueError("Unexpected fixture pixel layout")
            y, u, v = [np.frombuffer(p, np.uint8).reshape(-1, p.line_size)[:p.height, :p.width]
                       for p in frame.planes]
            uv = np.stack([u, v], axis=-1)
            expected = frames[count]
            for plane, key in ((y, "Y"), (uv, "CbCr")):
                if hashlib.sha256(plane.tobytes()).hexdigest() != expected[key]:
                    raise ValueError(f"Reference frame {count+1} {key} differs")
            y = y[4::10, 4::10].astype(np.int32)
            cb = u[2::5, 2::10].astype(np.int32) - 128
            cr = v[2::5, 2::10].astype(np.int32) - 128
            yy = np.full((256, 384), 16, np.uint8)
            cc = np.full((256, 384), 128, np.uint8)
            yy[20:236] = np.clip(16 + ((220*y + (22*cb+43*cr).repeat(2,axis=1) + 128) >> 8), 16, 235)
            cc[20:236,::2] = np.clip(128 + ((223*cb - 25*cr + 128) >> 8), 16, 240)
            cc[20:236,1::2] = np.clip(128 + ((221*cr - 16*cb + 128) >> 8), 16, 240)
            digest.update(yy.tobytes())
            digest.update(cc.tobytes())
            count += 1
    if count != 8:
        raise ValueError("Expected eight display frames")
    return digest.hexdigest()
