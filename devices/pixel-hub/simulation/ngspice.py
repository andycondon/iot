"""Run SPICE netlists through the ngspice library that comes with KiCad.

Nothing here knows about a particular board. Set NGSPICE_LIB if KiCad isn't in its usual place on a Mac.
"""
import ctypes as C
import multiprocessing
import os

LIBRARY = os.environ.get(
    "NGSPICE_LIB", "/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.0.dylib")


class SimulationError(Exception):
    pass


class _VectorInfo(C.Structure):
    _fields_ = [("name", C.c_char_p), ("type", C.c_int), ("flags", C.c_short),
                ("real", C.POINTER(C.c_double)), ("complex", C.c_void_p), ("length", C.c_int)]


def _run(job):
    """Run one (netlist, vector names) job. Returns the vectors by name, or the log as a string."""
    netlist, names = job
    log = []
    send_char = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)(
        lambda text, *_: log.append(text.decode(errors="replace")) or 0)
    send_stat = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)(lambda *_: 0)
    on_exit = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)(lambda *_: 0)
    spice = C.CDLL(LIBRARY)
    spice.ngGet_Vec_Info.restype = C.POINTER(_VectorInfo)
    spice.ngGet_Vec_Info.argtypes = [C.c_char_p]
    spice.ngSpice_Init(send_char, send_stat, on_exit, None, None, None, None)
    lines = [line.encode() for line in netlist.splitlines() if line.strip()]
    spice.ngSpice_Circ((C.c_char_p * (len(lines) + 1))(*lines, None))
    spice.ngSpice_Command(b"run")
    result = {}
    for name in names:
        info = spice.ngGet_Vec_Info(name.encode())
        if not info or info.contents.length == 0:
            return "\n".join(log[-20:])
        result[name] = info.contents.real[:info.contents.length]
    return result


def run_all(jobs):
    """Run (netlist, vector names) jobs in parallel, each in a fresh process, and keep their order."""
    if not os.path.exists(LIBRARY):
        raise SimulationError(f"no ngspice library at {LIBRARY}; set NGSPICE_LIB")
    context = multiprocessing.get_context("spawn")
    with context.Pool(min(8, os.cpu_count() or 1), maxtasksperchild=1) as pool:
        results = pool.map(_run, jobs, chunksize=1)
    for (netlist, _), result in zip(jobs, results):
        if isinstance(result, str):
            raise SimulationError(f"ngspice failed on:\n{netlist}\n{result}")
    return results
