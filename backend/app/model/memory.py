"""Small, dependency-free host and accelerator memory helpers."""
from __future__ import annotations

import ctypes
import os
from typing import Any


class InsufficientMemoryError(RuntimeError):
    pass


def host_memory() -> dict[str, int | None]:
    try:
        if os.name == "nt":
            class MemoryStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            status = MemoryStatus()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return {"total_bytes": status.ullTotalPhys, "available_bytes": status.ullAvailPhys}
        else:
            page_size = os.sysconf("SC_PAGE_SIZE")
            pages = os.sysconf("SC_PHYS_PAGES")
            available = os.sysconf("SC_AVPHYS_PAGES")
            return {"total_bytes": page_size * pages, "available_bytes": page_size * available}
    except (AttributeError, OSError, ValueError):
        pass
    return {"total_bytes": None, "available_bytes": None}


def accelerator_memory(torch: Any) -> dict[str, int | str | None]:
    if torch.cuda.is_available():
        free, total = torch.cuda.mem_get_info(0)
        return {"device": torch.cuda.get_device_name(0), "free_bytes": free, "total_bytes": total}
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return {"device": "Apple Metal (MPS)", "free_bytes": None, "total_bytes": None}
    return {"device": "CPU", "free_bytes": None, "total_bytes": None}


def estimate_checkpoint_bytes(files: list[Any]) -> int | None:
    sizes = []
    for file in files:
        if isinstance(file, dict):
            name = file.get("rfilename", file.get("name", ""))
            size = file.get("size", file.get("size_bytes"))
            lfs_size = None
        else:
            name = getattr(file, "rfilename", "")
            size = getattr(file, "size", None)
            lfs = getattr(file, "lfs", None)
            lfs_size = getattr(lfs, "size", None) if lfs is not None else None
        if not name.endswith(".safetensors"):
            continue
        if size is None:
            size = lfs_size
        if isinstance(size, int) and size > 0:
            sizes.append(size)
    return sum(sizes) if sizes else None


def check_memory_capacity(checkpoint_bytes: int | None, host_available_bytes: int | None,
                          accelerator_free_bytes: int | None = None) -> tuple[int | None, int | None]:
    """Return the rough estimate/capacity and fail before loading if metadata proves it cannot fit."""
    if checkpoint_bytes is None:
        return None, None
    required = int(checkpoint_bytes * 1.3)
    capacity = (host_available_bytes or 0) + (accelerator_free_bytes or 0)
    if capacity and required > capacity:
        raise InsufficientMemoryError(
            f"Insufficient available memory before weight loading: checkpoint files total "
            f"{checkpoint_bytes:,} bytes; a rough load estimate is {required:,} bytes, "
            f"while host RAM plus accelerator free memory is {capacity:,} bytes. "
            "This estimate is approximate; free memory or use hardware with more capacity."
        )
    return required, capacity or None
