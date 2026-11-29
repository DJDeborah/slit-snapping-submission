"""Read Windows physical/commit headroom using only the standard library."""
import ctypes, json, os

class PerformanceInformation(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in
        ['CommitTotal','CommitLimit','CommitPeak','PhysicalTotal','PhysicalAvailable',
         'SystemCache','KernelTotal','KernelPaged','KernelNonpaged','PageSize']]+[
        ('HandleCount',ctypes.c_ulong),('ProcessCount',ctypes.c_ulong),('ThreadCount',ctypes.c_ulong)]

def memory_headroom():
    if os.name!='nt':return {}
    info=PerformanceInformation();info.cb=ctypes.sizeof(info)
    fn=ctypes.WinDLL('psapi').GetPerformanceInfo
    fn.argtypes=[ctypes.POINTER(PerformanceInformation),ctypes.c_ulong];fn.restype=ctypes.c_int
    if not fn(ctypes.byref(info),info.cb):raise ctypes.WinError()
    scale=info.PageSize/1048576.0
    return dict(free_physical_mb=info.PhysicalAvailable*scale,free_commit_mb=(info.CommitLimit-info.CommitTotal)*scale,
        commit_total_mb=info.CommitTotal*scale,commit_limit_mb=info.CommitLimit*scale)

if __name__=='__main__':print(json.dumps(memory_headroom(),indent=2))
