"""Izolacja procesów narzędzi w Windows przez Job Object.

- KILL_ON_JOB_CLOSE: zamknięcie uchwytu (także awaria Runnera) zabija całe drzewo procesów narzędzia;
- limit pamięci na zadanie i limit liczby aktywnych procesów;
- terminate() kończy wszystkie procesy zadania naraz (pewniejsze niż taskkill /T).

Na innych systemach klasa jest pustą zaślepką (KM3: cgroups / setrlimit).
"""
from __future__ import annotations

import os

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _k = ctypes.WinDLL("kernel32", use_last_error=True)

    class _IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("r", "w", "o", "rb", "wb", "ob")]

    class _BASIC(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _EXT(ctypes.Structure):
        _fields_ = [("Basic", _BASIC), ("Io", _IO), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _k.CreateJobObjectW.restype = wintypes.HANDLE
    _k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                             ctypes.c_void_p]
    _k.OpenProcess.restype = wintypes.HANDLE
    _k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k.CloseHandle.argtypes = [wintypes.HANDLE]

    _KILL_ON_CLOSE, _ACTIVE_PROCESS, _JOB_MEMORY = 0x2000, 0x0008, 0x0200
    _EXT_INFO = 9

    class JobSandbox:
        def __init__(self, memory_mb: int | None = 4096, max_processes: int | None = 64):
            self.h = _k.CreateJobObjectW(None, None)
            if not self.h:
                raise OSError(ctypes.get_last_error(), "CreateJobObjectW")
            info = _EXT()
            info.Basic.LimitFlags = _KILL_ON_CLOSE
            if memory_mb:
                info.Basic.LimitFlags |= _JOB_MEMORY
                info.JobMemoryLimit = memory_mb * 1024 * 1024
            if max_processes:
                info.Basic.LimitFlags |= _ACTIVE_PROCESS
                info.Basic.ActiveProcessLimit = max_processes
            if not _k.SetInformationJobObject(self.h, _EXT_INFO, ctypes.byref(info), ctypes.sizeof(info)):
                raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
            self.limits = {"memory_mb": memory_mb, "max_processes": max_processes}

        def assign(self, pid: int) -> bool:
            ph = _k.OpenProcess(0x0001 | 0x0100, False, pid)  # PROCESS_TERMINATE | PROCESS_SET_QUOTA
            if not ph:
                return False
            try:
                return bool(_k.AssignProcessToJobObject(self.h, ph))
            finally:
                _k.CloseHandle(ph)

        def peak_memory_mb(self) -> float:
            info = _EXT()
            if _k.QueryInformationJobObject(self.h, _EXT_INFO, ctypes.byref(info), ctypes.sizeof(info), None):
                return round(info.PeakJobMemoryUsed / 1048576, 1)
            return 0.0

        def terminate(self) -> None:
            if self.h:
                _k.TerminateJobObject(self.h, 1)

        def close(self) -> None:
            if self.h:
                _k.CloseHandle(self.h)
                self.h = None

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.close()
else:
    class JobSandbox:  # zaślepka
        def __init__(self, memory_mb=None, max_processes=None):
            self.limits = {}

        def assign(self, pid):
            return False

        def peak_memory_mb(self):
            return 0.0

        def terminate(self):
            pass

        def close(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass
