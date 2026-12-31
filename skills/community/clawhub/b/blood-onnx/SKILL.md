---
name: blood-onnx
description: Create, run, and inspect ONNX models from Blood. Use when a Blood application needs ONNX Runtime, named tensors, CPU inference, CUDA, or a Python parity check.
homepage: https://psyb0t.github.io/blood-onnx/
user-invocable: true
---

# Blood ONNX

Use the [documentation index](https://psyb0t.github.io/blood-onnx/llms.txt) to find Markdown guides. For inference, read the [quick start](https://psyb0t.github.io/blood-onnx/getting-started.md) and the [API and tensor format](https://psyb0t.github.io/blood-onnx/api.md). Confirm the project's Blood and ONNX Runtime versions before changing its manifest.

1. For a CLI task, use `make inspect MODEL=/path/to/model.onnx` to discover port names and dimensions. Run the CLI with a JSON array containing a tensor for each required input. Use the model's actual preprocessing and feature order.
2. In Blood code, add the tagged dependency from the quick start and grant its foreign function interface access. Provide `blood_onnx.Runtime` at the application boundary and call `inspect` or `run`. Only grant native execution for a dependency you trust.
3. Encode dense input bytes in little-endian, row-major order. Resolve dynamic dimensions to concrete values. Match the model's ONNX element type and preserve the names from inspection.
4. CPU is the default. Use CUDA with the matching ONNX Runtime GPU build and installed CUDA libraries. Enable strict CUDA mode when the caller requires every operator to run without CPU fallback.
5. Verify the native build against real model inputs. Compare shapes, element types and values with a known reference, such as Python ONNX Runtime. Keep private model files out of the repository.

To create a model from Blood, follow the [authoring guide](https://psyb0t.github.io/blood-onnx/authoring.md). Start with `make model-example` and validate the resulting graph with the ONNX checker.

Load trusted models and external weights. Isolate untrusted files in a restricted process with bounded resources. See the [security guide](https://psyb0t.github.io/blood-onnx/security/).
