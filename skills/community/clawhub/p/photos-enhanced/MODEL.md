# TinyCLIP model

SmartGo converted TinyCLIP ViT-8M/16 Text-3M YFCC15M to Core ML and applied four-bit block quantization. Original TinyCLIP weights are MIT licensed. The upstream tokenizer is distributed with the model.

- [TinyCLIP upstream model](https://huggingface.co/wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M)
- [TinyCLIP paper and code](https://github.com/microsoft/Cream/tree/main/TinyCLIP)

## MobileFaceNet

SmartGo converted the MobileFaceNet v1.0 scripted checkpoint to Core ML with 8-bit weights. The model is Apache-2.0 licensed. Its 128-dimensional outputs are used for local face similarity.

- [MobileFaceNet upstream model and source](https://github.com/foamliu/MobileFaceNet/releases/tag/v1.0)
- [Upstream Apache-2.0 license](https://github.com/foamliu/MobileFaceNet/blob/master/LICENSE)
