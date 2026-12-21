from pathlib import Path
src=Path('../reference/psi/include/parlaylib/include/parlay/scheduler.h')
s=src.read_text()
s=s.replace('void wait_until(F&& done, bool conservative = false) {','void wait_until(F&& done, bool conservative = false) {\n    profile::pause();')
s=s.replace('do_work_until(std::forward<F>(done));\n    }','do_work_until(std::forward<F>(done));\n    }\n    profile::resume(worker_id());')
s=s.replace('if (job)(*job)();','if (job){profile::resume(worker_id());(*job)();profile::pause();}')
s=s.replace('      (*job)();','      profile::resume(worker_id()); (*job)(); profile::pause();')
assert s.count('profile::resume')==3 and s.count('profile::pause')==3
Path('compat/profile_scheduler.h').write_text(s)
