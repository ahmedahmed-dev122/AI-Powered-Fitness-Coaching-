from pathlib import Path
import os,sys,threading,time,http.client,json,csv,uuid,socket
from time import perf_counter as clock
import cv2,numpy as np,mediapipe as mp,psycopg,uvicorn
from fastapi import FastAPI,Request
from pydantic import BaseModel,ConfigDict,Field
root=Path(sys.argv[1])
app=FastAPI()
run=uuid.uuid4().hex
db=os.environ['FORMORA_DSN']
audit=[]
class Summary(BaseModel):
 model_config=ConfigDict(extra='forbid',strict=True)
 clip:int=Field(ge=1,le=10)
 reps:int=Field(ge=0,le=150)
@app.post('/sets',status_code=201)
async def save(s:Summary,request:Request):
 body=await request.body()
 assert json.loads(body)==s.model_dump()
 with psycopg.connect(db) as conn:
  conn.execute('INSERT INTO formora_trial VALUES (%s,%s,%s)',(run,s.clip,s.reps))
 audit.append(dict(method=request.method,path=request.url.path,body=body.decode(),bytes=len(body)))
 return {'saved':s.clip}
with psycopg.connect(db) as conn:
 print(conn.info.server_version,flush=True)
 conn.execute('CREATE TABLE IF NOT EXISTS formora_trial (trial text,clip int,reps int,PRIMARY KEY(trial,clip))')
sock=socket.socket()
sock.bind(('127.0.0.1',0))
server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True).start()
for _ in range(200):
 if server.started:break
 time.sleep(.05)
assert server.started
v=mp.tasks.vision
rows=[]
for i in range(1,11):
 c=cv2.VideoCapture(str(root/f'{i}.mp4'))
 frames=[]
 with v.PoseLandmarker.create_from_options(v.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(root/'model.task')),running_mode=v.RunningMode.VIDEO)) as m:
  start=clock()
  n=hits=count=0
  phase=0
  while True:
   ok,f=c.read()
   if not ok:break
   h,w=f.shape[:2]
   p=m.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(f,cv2.COLOR_BGR2RGB)),round(n*1000/c.get(5))).pose_landmarks
   n+=1
   if not p or len(p[0])!=33:continue
   hits+=1
   a,b,d=[np.array([p[0][k].x*w,p[0][k].y*h]) for k in (11,13,15)]
   x,y=a-b,d-b
   angle=np.degrees(np.arccos(np.clip(x@y/(np.linalg.norm(x)*np.linalg.norm(y)+1e-9),-1,1)))
   if angle>150:
    count+=phase==2
    phase=1
   elif angle<105 and phase==1:phase=2

  elapsed=clock()-start
 c.release()
 assert n==150
 payload=json.dumps(dict(clip=i,reps=count),separators=(',',':'))
 client=http.client.HTTPConnection(*sock.getsockname(),timeout=10)
 start=clock()
 client.request('POST','/sets',payload,{'Content-Type':'application/json'})
 response=client.getresponse()
 result=response.read()
 ms=(clock()-start)*1000
 client.close()
 assert response.status==201 and json.loads(result)=={'saved':i}
 assert audit[-1]['body']==payload
 ref=[2,2,2,2,1,2,2,1,2,3][i-1]
 rows.append([i,n,hits,count,ref,abs(count-ref),round(elapsed,6),round(n/elapsed,2),round(ms,3),response.status,len(payload)])
 print(rows[-1],flush=True)
with psycopg.connect(db) as conn:
 saved=conn.execute('SELECT clip,reps FROM formora_trial WHERE trial=%s ORDER BY clip',(run,)).fetchall()
assert saved==[(r[0],r[3]) for r in rows] and len(audit)==10
server.should_exit=True
Path('requests.json').write_text(json.dumps(dict(trial=run,requests=audit,database_readback=saved),indent=2))
with open('measurements.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow('clip frames detected reps visual absolute_error seconds fps latency_ms status request_bytes'.split())
 w.writerows(rows)
print(1500/sum(r[6] for r in rows),sum(r[8] for r in rows)/10,max(r[8] for r in rows),sum(r[-1] for r in rows))
