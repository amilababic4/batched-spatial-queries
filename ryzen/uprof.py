from history import *
tool='AMDuProfCLI'
info=sp.check_output([tool,'info','--system'],text=True)
(out/'uprof.txt').write_text('\n'.join(x.rstrip() for x in info.splitlines()).strip()+'\n')
for v in range(10):
    try:
        args=cmd(v)+(['--no-check','--profile-repeats','100'] if v<7 else [])
        loc=b/f'tbp{v}'
        report=b/f'report{v}.csv'
        sp.run([tool,'collect','--config','tbp','-o',loc,*args],check=True,timeout=600)
        sp.run([tool,'report','-i',loc,'--report-output',report],check=True,timeout=300)
        data=report.read_text(errors='replace')
        (out/report.name).write_text(data.replace(str(root),'PROJECT').replace(str(Path.home()),'HOME'))
    except Exception as e: print(e,flush=True)
