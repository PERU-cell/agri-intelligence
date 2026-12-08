"""EfficientNet-B0 (ImageNet) as a fixed feature extractor, shared by training and the API."""
from pathlib import Path

import timm
import torch
from PIL import Image
from torchvision import transforms

ROOT = Path(__file__).resolve().parents[1]
BACKBONE = ROOT / "models" / "efficientnet_b0.pth"
URL = "https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/efficientnet_b0_ra-3dd342df.pth"

preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def load_backbone():
    if not BACKBONE.exists():
        torch.hub.download_url_to_file(URL, str(BACKBONE))
    net = timm.create_model("efficientnet_b0", pretrained=False)
    net.load_state_dict(torch.load(BACKBONE, weights_only=True))
    net.reset_classifier(0)
    return net.eval()


@torch.inference_mode()
def embed(net, images: list[Image.Image]):
    return net(torch.stack([preprocess(i.convert("RGB")) for i in images])).numpy()
