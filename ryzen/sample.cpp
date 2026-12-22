// Diagnostic sampling restricted to the benchmark launched by this program.
#include <windows.h>
#include <tlhelp32.h>
#include <psapi.h>
#include <cstdio>
#include <map>
#include <random>
#include <string>
int main(int argc,char **argv) {
    if(argc<2)return 1;
    std::string cmd;
    for(int j=1;j<argc;j++)cmd+=" \""+std::string(argv[j])+"\"";
    STARTUPINFOA si{sizeof(si)};
    PROCESS_INFORMATION p{};
    if(!CreateProcessA(argv[1],cmd.data()+1,nullptr,nullptr,FALSE,0,nullptr,nullptr,&si,&p))return 2;
    std::mt19937 rng(42);
    std::map<DWORD,ULONG64> last;
    HMODULE m=nullptr;
    MODULEINFO info{};
    DWORD len;
    while(WaitForSingleObject(p.hProcess,3+rng()%9)==WAIT_TIMEOUT){
        if(!info.SizeOfImage){
            if(!EnumProcessModules(p.hProcess,&m,sizeof(m),&len)||
               !GetModuleInformation(p.hProcess,m,&info,sizeof(info)))continue;
        }
        auto h=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);
        if(h==INVALID_HANDLE_VALUE)continue;
        THREADENTRY32 e{sizeof(e)};
        for(BOOL ok=Thread32First(h,&e);ok;ok=Thread32Next(h,&e)){
            if(e.th32OwnerProcessID!=p.dwProcessId)continue;
            HANDLE t=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,e.th32ThreadID);
            if(!t)continue;
            ULONG64 cycles=0;
            auto &prev=last[e.th32ThreadID];
            if(QueryThreadCycleTime(t,&cycles)&&prev&&cycles>prev+100000){
                CONTEXT ctx{};ctx.ContextFlags=CONTEXT_CONTROL;
                if(SuspendThread(t)!=DWORD(-1)){
                    BOOL valid=GetThreadContext(t,&ctx);
                    ResumeThread(t);
                    if(valid){
                        auto rva=ctx.Rip-reinterpret_cast<uintptr_t>(m);
                        fprintf(stderr,"S %llx\n",rva<info.SizeOfImage?rva+0x140000000ULL:0ULL);
                    }
                }
            }
            prev=cycles;
            CloseHandle(t);
        }
        CloseHandle(h);
    }
    DWORD code;
    GetExitCodeProcess(p.hProcess,&code);
    CloseHandle(p.hThread);CloseHandle(p.hProcess);
    return code;
}
