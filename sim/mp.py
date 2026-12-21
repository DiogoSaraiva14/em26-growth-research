import struct,sys
def dec(b,i=0):
    t=b[i]; i+=1
    if t<=0x7f: return t,i
    if t>=0xe0: return t-256,i
    if 0x80<=t<=0x8f: return dmap(b,i,t&15)
    if 0x90<=t<=0x9f: return darr(b,i,t&15)
    if 0xa0<=t<=0xbf: n=t&31; return b[i:i+n].decode('utf-8','replace'),i+n
    if t==0xc0: return None,i
    if t==0xc2: return False,i
    if t==0xc3: return True,i
    if t in(0xc4,0xc5,0xc6):
        s={0xc4:1,0xc5:2,0xc6:4}[t]; n=int.from_bytes(b[i:i+s],'big'); i+=s; return b[i:i+n],i+n
    if t==0xca: return struct.unpack('>f',b[i:i+4])[0],i+4
    if t==0xcb: return struct.unpack('>d',b[i:i+8])[0],i+8
    if 0xcc<=t<=0xcf: s=1<<(t-0xcc); return int.from_bytes(b[i:i+s],'big'),i+s
    if 0xd0<=t<=0xd3: s=1<<(t-0xd0); return int.from_bytes(b[i:i+s],'big',signed=True),i+s
    if t in(0xd9,0xda,0xdb):
        s={0xd9:1,0xda:2,0xdb:4}[t]; n=int.from_bytes(b[i:i+s],'big'); i+=s; return b[i:i+n].decode('utf-8','replace'),i+n
    if t in(0xdc,0xdd):
        s=2 if t==0xdc else 4; n=int.from_bytes(b[i:i+s],'big'); return darr(b,i+s,n)
    if t in(0xde,0xdf):
        s=2 if t==0xde else 4; n=int.from_bytes(b[i:i+s],'big'); return dmap(b,i+s,n)
    if 0xd4<=t<=0xd8: s=1<<(t-0xd4); return ('ext',b[i:i+1+s]),i+1+s
    if t in(0xc7,0xc8,0xc9):
        s={0xc7:1,0xc8:2,0xc9:4}[t]; n=int.from_bytes(b[i:i+s],'big'); return ('ext',b[i:i+s+1+n]),i+s+1+n
    raise ValueError(hex(t)+' at '+str(i-1))
def darr(b,i,n):
    o=[]
    for _ in range(n):
        v,i=dec(b,i); o.append(v)
    return o,i
def dmap(b,i,n):
    o={}
    for _ in range(n):
        k,i=dec(b,i); v,i=dec(b,i)
        o[k if not isinstance(k,(list,dict)) else str(k)]=v
    return o,i
