import pickle, gzip, hashlib, io, sys, subprocess, zlib
import pandas as pd
df = pickle.loads(open(sys.argv[1],"rb").read()); T = sys.argv[2]; name = sys.argv[3]
fmts = {"default":None, "iso_us_z":"%Y-%m-%d %H:%M:%S.%f%z", "isoT_us_z":"%Y-%m-%dT%H:%M:%S.%f%z"}
def gz(data, lvl, fname):
    bio = io.BytesIO()
    with gzip.GzipFile(filename=fname, mode="wb", fileobj=bio, compresslevel=lvl, mtime=0) as g: g.write(data)
    return bio.getvalue()
n=0
for fn, f in fmts.items():
    txt = df.to_csv(date_format=f).encode()
    for lvl in range(1,10):
        for fname in ["", name[:-3], name]:
            n+=1
            if hashlib.sha256(gz(txt,lvl,fname)).hexdigest()==T: print("MATCH",fn,lvl,repr(fname))
        for cli in (["gzip","-n",f"-{lvl}","-c"],):
            n+=1
            b=subprocess.run(cli,input=txt,capture_output=True).stdout
            if hashlib.sha256(b).hexdigest()==T: print("MATCH cli",fn,lvl)
print("tried",n, "zlib",zlib.ZLIB_VERSION)
