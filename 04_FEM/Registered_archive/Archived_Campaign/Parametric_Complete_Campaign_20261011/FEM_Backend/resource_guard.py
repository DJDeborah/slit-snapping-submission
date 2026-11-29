"""Read physical and Windows commit headroom; free RAM alone is insufficient."""
import ctypes
import os
import psutil

class PerformanceInformation(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in
        ['CommitTotal','CommitLimit','CommitPeak','PhysicalTotal','PhysicalAvailable',
         'SystemCache','KernelTotal','KernelPaged','KernelNonpaged','PageSize']]+[
        ('HandleCount',ctypes.c_ulong),('ProcessCount',ctypes.c_ulong),('ThreadCount',ctypes.c_ulong)]

def memory_headroom():
    result={'free_physical_mb':psutil.virtual_memory().available/1048576.0,
            'free_commit_mb':None}
    if os.name=='nt':
        info=PerformanceInformation();info.cb=ctypes.sizeof(info)
        fn=ctypes.WinDLL('psapi').GetPerformanceInfo
        fn.argtypes=[ctypes.POINTER(PerformanceInformation),ctypes.c_ulong]
        fn.restype=ctypes.c_int
        if not fn(ctypes.byref(info),info.cb):raise ctypes.WinError()
        result.update(free_commit_mb=(info.CommitLimit-info.CommitTotal)*info.PageSize/1048576.0,
                      commit_total_mb=info.CommitTotal*info.PageSize/1048576.0,
                      commit_limit_mb=info.CommitLimit*info.PageSize/1048576.0)
    return result

if __name__=='__main__':
    import json
    print(json.dumps(memory_headroom(),indent=2))
