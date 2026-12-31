import urllib.request,struct,json,hashlib,math,concurrent.futures
entries={'dem':(3856217849,4387850510,15037719,3345557044),'aux':(2629406924,3006843207,8992603,2898570662)}
def probe(item):
 kind,(offset,total,size,crc)=item;u=f'https://zenodo.org/api/records/24483836/files/NepalDTM_v2.1_{kind}_cog.zip/content';records=[];used=0
 def get(o,n,name):
  nonlocal used
  assert n>0 and used+n<=256*1024
  req=urllib.request.Request(u,headers={'Range':f'bytes={o}-{o+n-1}','Accept-Encoding':'identity'})
  with urllib.request.urlopen(req,timeout=30) as r:
   assert r.status==206 and r.headers.get('Content-Range')==f'bytes {o}-{o+n-1}/{total}',(r.status,r.headers.get('Content-Range'))
   b=r.read(n+1);assert len(b)==n
  used+=n;records.append(dict(name=name,offset=o,bytes=n,sha256=hashlib.sha256(b).hexdigest(),status=206,content_range=f'bytes {o}-{o+n-1}/{total}'));return b
 h=get(offset,30,'zip-local-header');sig,ver,flags,method,tm,dt,c,cs,us,fn,ex=struct.unpack('<4s5H3I2H',h);assert sig==b'PK\x03\x04' and method==0 and cs==us==size and c==crc and not(flags&8)
 name=get(offset+30,fn+ex,'zip-name');assert name[:fn].decode()==f'E0480N3096_{kind}.tif';base=offset+30+fn+ex
 t=get(base,8,'tiff-header');assert t[:4]==b'II*\0';ifd=struct.unpack_from('<I',t,4)[0]
 n=struct.unpack('<H',get(base+ifd,2,'ifd-count'))[0];assert n<256
 b=get(base+ifd+2,12*n+4,'ifd');tags={}
 for i in range(n):
  tag,typ,count,val=struct.unpack_from('<HHII',b,12*i);tags[tag]=(typ,count,val,b[12*i+8:12*i+12])
 fmt={1:'B',2:'s',3:'H',4:'I',5:'II',8:'h',9:'i',11:'f',12:'d'}
 def values(tag):
  typ,num,val,raw=tags[tag];f=fmt[typ];length=struct.calcsize('<'+f)*num
  x=raw[:length] if length<=4 else get(base+val,length,f'tag-{tag}')
  assert len(x)==length
  return list(struct.unpack('<'+str(num)+f,x)) if typ!=2 else x.decode('ascii',errors='replace').rstrip('\0')
 sizes={str(k):values(k) for k in [256,257,258,259,277,284,322,323,324,325,33550,33922,34735] if k in tags}
 w,h=sizes['256'][0],sizes['257'][0];tw,th=sizes['322'][0],sizes['323'][0];offs=sizes.pop('324');counts=sizes.pop('325');assert w==h==3000 and len(offs)==len(counts)
 xmin,ymin,xmax,ymax=487200,3098400,493200,3103200
 tie=sizes['33922'];px=sizes['33550'][0];assert px==8 and tie[:3]==[0,0,0]
 x0=math.floor((xmin-tie[3])/px);x1=math.ceil((xmax-tie[3])/px);y0=math.floor((tie[4]-ymax)/px);y1=math.ceil((tie[4]-ymin)/px)
 ntx=math.ceil(w/tw);nty=math.ceil(h/th);planes=len(counts)//(ntx*nty);assert planes>=1 and len(counts)==ntx*nty*planes
 ids=[p*ntx*nty+j*ntx+i for p in range(planes) for j in range(y0//th,(y1-1)//th+1) for i in range(x0//tw,(x1-1)//tw+1)]
 assert all(0<=i<len(counts) for i in ids)
 return dict(kind=kind,header_transfer_bytes=used,member_sha_prior_verified_only=True,zip_method=method,member_data_offset=base,member_bytes=size,tiff_tags=sizes,roi_world_bounds=[xmin,ymin,xmax,ymax],roi_pixel_window=[x0,y0,x1-x0,y1-y0],roi_tile_count=len(ids),roi_tile_payload_bytes=sum(counts[i] for i in ids),roi_tile_ranges=[[base+offs[i],counts[i]] for i in ids],records=records,scope='TIFF metadata only; no pixel tiles read, prior full-member CRC from previous checkpoint not rechecked here.')
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 results=list(ex.map(probe,entries.items()))
assert sum(r['header_transfer_bytes'] for r in results)<=512*1024
print(json.dumps(results,indent=2))
