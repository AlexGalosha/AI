"""Run held-out second-glyph contextual prediction experiment."""
import argparse,hashlib,json
from pathlib import Path
from voynich.ivtff import load_ivtff
from kircher.context_probe_second import run_second_glyph_probe

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--input",default="data/ZL3b-n.txt")
 p.add_argument("--output",default="results/second-glyph-v1")
 p.add_argument("--folds",type=int,default=5)
 p.add_argument("--permutations",type=int,default=500)
 a=p.parse_args(); path=Path(a.input); raw=path.read_bytes()
 result=run_second_glyph_probe(load_ivtff(path),a.folds,a.permutations)
 out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
 report={"corpus_sha256":hashlib.sha256(raw).hexdigest(),"result":result}
 (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
