"""Optional local Piper CLI adapter. Requires a preinstalled executable and a licensed local model. No downloads."""
import argparse, shutil, subprocess, tempfile
from pathlib import Path
import studio as v

def main():
    p=argparse.ArgumentParser();p.add_argument('text');p.add_argument('--model',required=True);p.add_argument('--piper',default='piper');p.add_argument('--out',required=True);x=p.parse_args();t=v.file_arg(x.text);m=v.file_arg(x.model); v.need(m.suffix=='.onnx' and Path(str(m)+'.json').is_file(),'Expected a local ONNX voice and companion .onnx.json');cmd=shutil.which(x.piper) or x.piper;cmd=str(v.file_arg(cmd)); out=Path(x.out).resolve();v.need(out.suffix.lower()=='.wav' and out.parent.is_dir() and not out.exists(),'Choose a new .wav path');text=t.read_text(encoding='utf-8-sig');v.need(bool(text.strip()),'Empty narration');
    with tempfile.TemporaryDirectory() as tmp:
        result=Path(tmp)/'voice.wav';subprocess.run([cmd,'--model',str(m),'--output_file',str(result)],input=text.encode('utf-8'),check=True);info=v.probe(result);v.need(info['seconds']>.1,'Empty voice');
        with result.open('rb') as src,out.open('xb') as dst:shutil.copyfileobj(src,dst)
    print(out)
if __name__=='__main__':main()
