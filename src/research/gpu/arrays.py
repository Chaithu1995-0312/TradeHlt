"""Call-time optional imports. All numerical state uses float64, including torch CPU."""
from dataclasses import dataclass
import importlib
import numpy as np


@dataclass(frozen=True)
class ArrayBackend:
    name: str
    module: object
    device: str

    def array(self, value):
        if self.name == "torch":
            return self.module.as_tensor(np.array(value, dtype=np.float64, copy=True),
                                         dtype=self.module.float64, device=self.device)
        return self.module.asarray(value, dtype=self.module.float64)

    def host(self, value):
        if self.name == "torch":
            return value.detach().cpu().numpy()
        if self.name == "cupy":
            return self.module.asnumpy(value)
        return np.asarray(value)

    def where(self, condition, yes, no):
        return self.module.where(condition, yes, no)


def get_backend(name="numpy", device="auto"):
    if name not in {"numpy", "torch", "cupy"}:
        raise ValueError("backend must be numpy, torch or cupy")
    module = importlib.import_module(name)
    if name == "numpy":
        if device not in {"auto", "cpu"}:
            raise ValueError("numpy requires CPU")
        return ArrayBackend(name, module, "cpu")
    if name == "torch":
        chosen = ("cuda" if module.cuda.is_available() else "cpu") if device == "auto" else device
        if chosen.startswith("cuda") and not module.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable")
        return ArrayBackend(name, module, chosen)
    if device not in {"auto", "cuda"}:
        raise ValueError("cupy requires CUDA")
    if module.cuda.runtime.getDeviceCount() == 0:
        raise RuntimeError("CuPy requires a CUDA device")
    return ArrayBackend(name, module, "cuda")
