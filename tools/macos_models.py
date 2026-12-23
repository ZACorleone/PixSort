"""Fetch the four published ONNX files for a local macOS build."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

folder = Path(__file__).resolve().parents[1] / 'ai'
manifest = json.loads((folder / 'manifest.json').read_text('utf8'))
sources = {
    'vision_model_quantized.onnx': 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx',
    'face_detection_yunet_2023mar.onnx': 'https://huggingface.co/opencv/face_detection_yunet/resolve/main',
    'facial_expression_recognition_mobilefacenet_2022july.onnx': 'https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/facial_expression_recognition',
    'object_detection_nanodet_2022nov.onnx': 'https://huggingface.co/opencv/object_detection_nanodet/resolve/main',
}


def verify(path):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != manifest[path.name]:
            raise ValueError(f'Checksum mismatch: {path.name}')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for name, base in sources.items():
            dest = folder / name
            if dest.exists():
                verify(dest)
                continue
            part = Path(tmp) / name
            subprocess.run(['curl', '-fL', '--retry', '2', '-o', str(part), f'{base}/{name}'], check=True)
            verify(part)
            part.replace(dest)
