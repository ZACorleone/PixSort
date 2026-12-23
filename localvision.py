"""CLIP image encoder. An on-demand subprocess owns all inference resources.
No network, image paths, temporary previews or persistent image embeddings.
"""
from contextlib import closing
from pathlib import Path
import struct,hashlib,json,os,sys,subprocess
ROOT=Path(__file__).resolve().parent/'ai'
LITE=sys.platform=='darwin' and getattr(sys,'frozen',False) and (ROOT/'lite.txt').is_file()
MODEL='CLIP ViT-B/32 · INT8'
VERSION='clip-b32-int8-2'
VISION_SHA='583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299'
SIDE=224
PIXELS=SIDE*SIDE*3
GENRES=('人物','纪实','街头','自然风光','城市风光','建筑','动物','花草微距','静物美食','运动','舞台演出','婚礼','交通工具','抽象','其他','待确认')

class Encoder:
    def __init__(self):
        import numpy as np
        model=ROOT/'vision_model_quantized.onnx'
        with model.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=VISION_SHA:raise RuntimeError('模型校验失败')
        if sys.platform=='darwin':
            from onnxruntime.capi import onnxruntime_pybind11_state as ort
        else:
            sys.path.insert(0,str(ROOT))
            try:import onnxruntime_pybind11_state as ort
            finally:sys.path.pop(0)
        if hasattr(ort,'disable_telemetry_events'):ort.disable_telemetry_events()
        options=ort.SessionOptions()
        options.log_severity_level=3
        options.intra_op_num_threads=min(3,os.cpu_count() or 1)
        options.inter_op_num_threads=1
        options.enable_cpu_mem_arena=False
        options.enable_mem_pattern=False
        options.add_session_config_entry('session.intra_op.allow_spinning','0')
        options.add_session_config_entry('session.disable_prepacking','1')
        self.session=ort.InferenceSession(options,str(model),True,False)
        self.session.initialize_session(['CPUExecutionProvider'],[{}],set())
        self.run=ort.RunOptions()
        def load_face(name,sha):
            path=ROOT/name
            with path.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=sha:raise ValueError(name+' 校验失败')
            net=ort.InferenceSession(options,str(path),True,False)
            net.initialize_session(['CPUExecutionProvider'],[{}],set())
            return net
        self.detector=load_face('face_detection_yunet_2023mar.onnx','8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4')
        self.emotions=load_face('facial_expression_recognition_mobilefacenet_2022july.onnx','4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9')
        self.body=load_face('object_detection_nanodet_2022nov.onnx','4b82da9944b88577175ee23a459dce2e26e6e4be573def65b1055dc2d9720186')
        self.tags=json.loads((ROOT/'tags.json').read_text('utf8'))
        self.text=np.load(ROOT/'tags.npy',allow_pickle=False)
        assert self.text.shape==(sum(map(len,self.tags.values())),512)
        self.center=np.array([.48145466,.4578275,.40821073],dtype='f')
        self.scale=np.array([.26862954,.26130258,.27577711],dtype='f')
        self.figure_center=np.array([103.53,116.28,123.675],dtype='f')
        self.figure_scale=np.array([57.375,57.12,58.395],dtype='f')
        self.bins=np.arange(8)
        self.body_outputs=[m.name for m in self.body.outputs_meta]
        self.layers=[stem+'_'+str(stride) for stem in ('cls','obj','bbox','kps') for stride in (8,16,32)]
        self.standard=np.array([[38.295,51.696],[73.532,51.501],[56.025,71.737],[41.549,92.366],[70.73,92.204]])
    def encode(self,pixels):
        import numpy as np
        x=np.frombuffer(pixels,dtype=np.uint8).reshape(SIDE,SIDE,3).astype('f')/255.
        x=np.ascontiguousarray(((x-self.center)/self.scale).transpose(2,0,1)[None])
        emb=self.session.run(['image_embeds'],{'pixel_values':x},self.run)[0][0]
        return self.text@(emb/max(np.linalg.norm(emb),1e-8))
    def figure(self,pixels,aspect):
        # Decode only the most convincing person. Match heads by stride, not output order.
        import numpy as np
        from PIL import Image
        with closing(Image.frombytes('RGB',(640,640),pixels)) as source:
            with closing(source.resize((416,416),Image.Resampling.BILINEAR)) as im:
                rgb416=np.asarray(im)
        x=rgb416.astype('f')
        x-=self.figure_center
        x/=self.figure_scale
        x=np.ascontiguousarray(x.transpose(2,0,1)[None])
        out=self.body.run(self.body_outputs,{'input.1':x},self.run)
        layers={(a.shape[1],a.shape[2]):a[0] for a in out}
        w,h=416*min(1,aspect),416*min(1,1/aspect)
        best={}
        for size in (52,26,13):
            probs=layers[size*size,80]
            idx=int(probs[:,0].argmax())
            score=float(probs[idx,0])
            if score<max(.22,best.get('score',0)) or probs[idx].argmax()!=0:continue
            stride=416//size
            v=layers[size*size,32][idx].reshape(4,8)
            e=np.exp(v-v.max(1,keepdims=True))
            l,t,r,b=(e@self.bins)/e.sum(axis=1)*stride
            row,col=divmod(idx,size)
            x0=(col+.5)*stride-.5-(416-w)/2
            y0=(row+.5)*stride-.5-(416-h)/2
            left,right=max(0,x0-l)/w,min(w,x0+r)/w
            top,bottom=max(0,y0-t)/h,min(h,y0+b)/h
            if right-left<.012 or bottom-top<.035:continue
            cx=(left+right)/2
            best=dict(score=round(score,3),area=round(float((right-left)*(bottom-top)),4),
                      bounds=(left,top,right,bottom),point=(float(cx),float((top+bottom)/2)),zone='左侧' if cx<.37 else '右侧' if cx>.63 else '中部')
        if best:
            # Use inner-body tones and the surrounding scene; exclude letterbox pixels.
            cx,cy=best['point']
            l,t,r,b=best.pop('bounds')
            def region(x1,y1,x2,y2):
                return rgb416[max(0,int(208+h*(y1-.5))):int(208+h*(y2-.5)),
                                      max(0,int(208+w*(x1-.5))):int(208+w*(x2-.5))]
            core=region((l+cx)/2,(t+cy)/2,(r+cx)/2,(b+cy)/2)
            if core.size:
                scene=region(0,0,1,1)
                rgb=core.mean((0,1))
                best['tone']=round(float((rgb-scene.mean((0,1)))@[.2126,.7152,.0722]))
                if max(rgb)-min(rgb)>40:
                    best['color']=('红','绿','蓝')[int(rgb.argmax())] if sorted(rgb)[2]-sorted(rgb)[1]>28 else ''
        return best

    def person(self,pixels,aspect,tags):
        # A second pass only on uncertain distant figures; keep no face crops or coordinates.
        hit=self.figure(pixels,aspect)
        kind,score,gap,agree=tags['figure']
        if not hit and kind=='有人' and agree and gap>=.009 and score>=.205:
            # A silhouette on the edge of a wide shot may disappear at 416px.
            from PIL import Image
            with closing(Image.frombytes('RGB',(640,640),pixels)) as im:
                w,h=640*min(1,aspect),640*min(1,1/aspect)
                for x,y in ((0,0),(288,0),(0,288),(288,288)):
                    with closing(im.crop((x,y,x+352,y+352))) as crop:
                        with closing(crop.resize((640,640),Image.Resampling.BILINEAR)) as tile:
                            candidate=self.figure(tile.tobytes(),1)
                    if candidate.get('score',0)<.55:continue
                    u,v=candidate.pop('point')
                    cx,cy=.5+(x+u*352-320)/w,.5+(y+v*352-320)/h
                    if not (0<cx<1 and 0<cy<1):continue
                    candidate.update(area=round(candidate['area']*352**2/(w*h),4),
                                     zone='左侧' if cx<.37 else '右侧' if cx>.63 else '中部')
                    return candidate
        if not hit:return {}
        cx,cy=hit.pop('point')
        if hit['area']<.05 and hit['score']<.55:
            from PIL import Image
            x=320+(cx-.5)*640*min(1,aspect)
            y=320+(cy-.5)*640*min(1,1/aspect)
            half=112 if hit['area']<.006 else 192
            box=(round(x)-half,round(y)-half,round(x)+half,round(y)+half)
            with closing(Image.frombytes('RGB',(640,640),pixels)) as im, closing(im.crop(box)) as tile:
                with closing(tile.resize((640,640),Image.Resampling.BILINEAR)) as resized:
                    check=self.figure(resized.tobytes(),1)
            if check and max(abs(a-.5) for a in check['point'])<.15:
                hit['confirm']=check['score']
        return hit

    def expression(self,pixels):
        import numpy as np
        from PIL import Image
        rgb=np.frombuffer(pixels,dtype=np.uint8).reshape(640,640,3)
        x=np.ascontiguousarray(rgb[:,:,::-1].transpose(2,0,1)[None],dtype='f')
        outs=self.detector.run(self.layers,{'input':x},self.run)
        candidates=[];self.face_seen=False
        for n,stride in enumerate((8,16,32)):
            scores=np.sqrt(np.maximum(0,outs[n]*outs[n+3])).ravel()
            for idx in np.flatnonzero(scores>.89):
                dx,dy,lw,lh=outs[6+n][0,idx]
                w,h=np.exp([lw,lh])*stride
                if min(w,h)<18:continue
                row,col=divmod(int(idx),640//stride)
                pts=(outs[9+n][0,idx].reshape(5,2)+[col,row])*stride
                eye=np.linalg.norm(pts[0]-pts[1])
                if eye<6 or not ((pts>=0)&(pts<640)).all():continue
                mouth=pts[3:].mean(0)-pts[:2].mean(0)
                if not .55*eye<np.linalg.norm(mouth)<2.6*eye or pts[1,0]<=pts[0,0] or mouth[1]<=0:continue
                if min(w,h)<42 or eye<17:
                    if scores[idx]>.915:self.face_seen=True
                    continue
                self.face_seen=True
                candidates.append((float(w*h*scores[idx]),pts))
        if not candidates:return ''
        # Estimate a similarity transform from the five detected landmarks.
        points=max(candidates,key=lambda x:x[0])[1]
        standard=self.standard
        a=standard-standard.mean(0);b=points-points.mean(0)
        mult=(a*b).sum()/(a*a).sum()
        rot=(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum()/(a*a).sum()
        mat=np.array([[mult,-rot],[rot,mult]])
        bias=points.mean(0)-mat@standard.mean(0)
        if np.sqrt(((standard@mat.T+bias-points)**2).mean())>max(4,mult*6):return '表情待确认'
        transform=tuple(np.column_stack((mat,bias)).ravel())
        with closing(Image.fromarray(rgb)) as im:
            with closing(im.transform((112,112),Image.Transform.AFFINE,transform,Image.Resampling.BILINEAR)) as crop:
                data=np.ascontiguousarray((np.asarray(crop,dtype='f')/127.5-1).transpose(2,0,1)[None])
        logits=self.emotions.run(['label'],{'data':data},self.run)[0][0]
        prob=np.exp(logits-logits.max());prob/=prob.sum()
        if prob.max()<.70 or np.std(data)<.16:return '表情待确认'
        return ('皱眉或紧绷','面部收紧','紧张神态','笑容','平静神态','低落神态','惊讶表情')[int(prob.argmax())]

    def predict(self,frames):
        import numpy as np
        sims=np.stack([self.encode(f) for f in frames])
        start=0
        result={}
        for group,names in self.tags.items():
            part=sims[:,start:start+len(names)];start+=len(names)
            scores=part.mean(axis=0)
            a,b=map(int,np.argsort(-scores)[:2])
            gap=float(scores[a]-scores[b])
            if group=='genre':
                result['alternatives']=[[names[j],round(float(scores[j]),4),round(float(part[0,j]),4)] for j in np.argsort(-scores)[:4]]
            # A CLIP margin is relative evidence, never a probability.
            agree=bool(np.all(part.argmax(axis=1)==a))
            result[group]=[names[a],round(float(scores[a]),4),round(gap,4),agree]
        return result

def stdpipe(number,reading):
    stream=sys.stdin if reading else sys.stdout
    if stream is not None:return stream.buffer
    import ctypes,msvcrt
    get=ctypes.windll.kernel32.GetStdHandle;get.restype=ctypes.c_void_p
    fd=msvcrt.open_osfhandle(get(number),os.O_BINARY|(os.O_RDONLY if reading else os.O_WRONLY))
    return os.fdopen(fd,'rb' if reading else 'wb')

def worker():
    os.environ['OPENBLAS_NUM_THREADS']='1'
    input_stream=stdpipe(-10,True);out=stdpipe(-11,False)
    def send(value):
        out.write(json.dumps(value,ensure_ascii=True).encode('ascii')+b'\n');out.flush()
    try:
        encoder=Encoder()
        send({'ready':VERSION})
        while True:
            n=input_stream.read(1)
            if not n:break
            if n not in (b'1',b'2'):raise ValueError('数据长度异常')
            frames=[input_stream.read(PIXELS) for _ in range(int(n))]
            if any(len(frame)!=PIXELS for frame in frames):break
            aspect,=struct.unpack('<f',input_stream.read(4))
            face=input_stream.read(640*640*3)
            if len(face)!=640*640*3:break
            tags=encoder.predict(frames)
            tags.pop('expression',None)
            tags.pop('face',None)
            expression=encoder.expression(face)
            send(dict(tags=tags,expression=expression,version=VERSION,face_seen=encoder.face_seen,body=encoder.person(face,aspect,tags)))
    except Exception as e:
        send({'error':str(e)[:240]})
        return 1
    return 0

class Session:
    def __init__(self):
        self.process=None
        self.error=''
        self.pending=None
    def receive(self):
        raw=self.process.stdout.readline(16384)
        if not raw:raise RuntimeError('分析进程未能启动或意外退出')
        data=json.loads(raw)
        if 'error' in data:raise RuntimeError(data['error'])
        return data
    def _send(self,im):
        if LITE or self.error:return None
        from PIL import Image,ImageOps
        try:
            if self.process is None:
                cmd=[sys.executable,'--local-ai'] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).resolve()),'--local-ai']
                self.process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if self.receive().get('ready')!=VERSION:raise RuntimeError('模型版本不匹配')
            # Compare the whole composition and a centered crop, in sequence.
            ratio=max(im.size)/min(im.size)
            pipe=self.process.stdin
            def write_frame(frame):
                if frame.mode=='RGB':pipe.write(frame.tobytes())
                else:
                    with closing(frame.convert('RGB')) as rgb:pipe.write(rgb.tobytes())
            pipe.write(b'2' if ratio>1.15 else b'1')
            with closing(im.resize((SIDE,SIDE),Image.Resampling.BICUBIC)) as frame:
                write_frame(frame)
            if ratio>1.15:
                with closing(ImageOps.fit(im,(SIDE,SIDE),Image.Resampling.BICUBIC)) as frame:
                    write_frame(frame)
            pipe.write(struct.pack('<f',im.width/im.height))
            with closing(ImageOps.pad(im,(640,640),method=Image.Resampling.BILINEAR,color=(0,0,0))) as face:
                write_frame(face)
            pipe.flush()
            return True
        except Exception as e:
            self.error=str(e)[:240];self.close();return False
    def queue(self,item,im):
        # A single outstanding request overlaps CPU inference with the next
        # file's decode. Never retain an image or a queue of pixel buffers.
        self.flush()
        if self._send(im):self.pending=item
    def flush(self):
        item,self.pending=self.pending,None
        if item is None:return
        try:item['ai']=self.receive()
        except Exception as e:
            self.error=str(e)[:240];self.close()
    def analyze(self,im):
        self.flush()
        if not self._send(im):return None
        try:return self.receive()
        except Exception as e:
            self.error=str(e)[:240];self.close();return None
    def close(self):
        self.flush()
        p=self.process
        if p is not None:
            self.process=None
            try:p.stdin.close()
            except OSError:pass
            try:p.wait(timeout=4)
            except subprocess.TimeoutExpired:p.terminate();p.wait()
            p.stdout.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

if __name__=='__main__' and '--local-ai' in sys.argv:sys.exit(worker())
