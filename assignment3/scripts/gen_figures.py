#!/usr/bin/env python3
"""
gen_figures.py - clean textbook-style diagrams for the Assignment 3 DSA report,
drawn with Pillow (no external diagram tools available).

Figures:
  fig1_compute.png      DNN/CNN computation reduces to matrix multiply (GEMM)
  fig2_dsa.png          macro-level block diagram of the DSA
  fig3_systolic.png     weight-stationary systolic MAC array dataflow
  fig4_train_infer.png  training (3 passes) vs inference (1 pass)
"""
from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample

FREG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FBLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FMONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def F(p, s): return ImageFont.truetype(p, s*S)

# palette
WHITE=(255,255,255); INK=(28,33,43); BORDER=(70,82,99); ARROW=(70,82,99)
MEM=(222,234,247); COMPUTE=(252,228,205); CTRL=(230,230,236); IO=(221,239,223)
HILITE=(255,247,214)

def canvas(w,h):
    img=Image.new("RGB",(w*S,h*S),WHITE); return img, ImageDraw.Draw(img)

def rrect(d, box, fill, r=8, border=BORDER, bw=2):
    x0,y0,x1,y1=[v*S for v in box]
    d.rounded_rectangle([x0,y0,x1,y1], radius=r*S, fill=fill, outline=border, width=bw*S)

def ctext(d, cx, cy, text, font, fill=INK, anchor="mm"):
    d.multiline_text((cx*S, cy*S), text, font=font, fill=fill, anchor=anchor,
                     align="center", spacing=4*S)

def ltext(d, x, y, text, font, fill=INK, anchor="lm"):
    d.multiline_text((x*S, y*S), text, font=font, fill=fill, anchor=anchor, spacing=4*S)

def arrow(d, p1, p2, color=ARROW, w=2, head=7, double=False):
    import math
    x1,y1=p1; x2,y2=p2
    d.line([(x1*S,y1*S),(x2*S,y2*S)], fill=color, width=w*S)
    def ah(px,py,qx,qy):
        ang=math.atan2(py-qy,px-qx); h=head*S; sp=0.5
        for s in (sp,-sp):
            d.line([(px*S,py*S),(px*S-h*math.cos(ang-s),py*S-h*math.sin(ang-s))],
                   fill=color,width=w*S)
    ah(x2,y2,x1,y1)
    if double: ah(x1,y1,x2,y2)

# ---------------------------------------------------------------- figure 1 ---
def fig1():
    W,H=1160,780
    img,d=canvas(W,H)
    big=F(FBLD,22); mid=F(FBLD,16); reg=F(FREG,15); sm=F(FREG,13); mono=F(FMONO,15)
    # Row A : neuron / fully-connected layer
    ltext(d,30,34,"(a)  A neuron and a fully-connected layer", mid)
    # input nodes
    xin=120; ys=[95,160,225]; labels=["x₁","x₂","x₃"]
    for y,lab in zip(ys,labels):
        d.ellipse([(xin-18)*S,(y-18)*S,(xin+18)*S,(y+18)*S],fill=MEM,outline=BORDER,width=2*S)
        ctext(d,xin,y,lab,reg)
    # sum node
    xs=400; ysum=160
    d.ellipse([(xs-26)*S,(ysum-26)*S,(xs+26)*S,(ysum+26)*S],fill=COMPUTE,outline=BORDER,width=2*S)
    ctext(d,xs,ysum,"Σ",F(FBLD,22))
    wl=["w₁","w₂","w₃"]
    for y,w in zip(ys,wl):
        arrow(d,(xin+20,y),(xs-26,ysum))
        ctext(d,(xin+xs)//2-6,(y+ysum)//2-12,w,sm,fill=(120,70,20))
    # activation
    xa=540
    rrect(d,(xa-40,ysum-24,xa+40,ysum+24),COMPUTE)
    ctext(d,xa,ysum,"f( )",reg)
    arrow(d,(xs+26,ysum),(xa-40,ysum))
    # output
    xo=700
    d.ellipse([(xo-18)*S,(ysum-18)*S,(xo+18)*S,(ysum+18)*S],fill=MEM,outline=BORDER,width=2*S)
    ctext(d,xo,ysum,"y",reg); arrow(d,(xa+40,ysum),(xo-18,ysum))
    # equation + note
    ltext(d,120,300,"y = f( Σ wᵢ·xᵢ + b )   —   one multiply-accumulate (MAC) per weight",mono)
    rrect(d,(760,95,1120,250),HILITE,border=(200,180,120))
    ctext(d,940,120,"A whole layer:",mid)
    ctext(d,940,170,"y = f( W x + b )",F(FMONO,17))
    ctext(d,940,215,"= a matrix × vector\n(matrix × matrix for a batch)",sm)
    # divider
    d.line([(30*S,345*S),(1130*S,345*S)],fill=(200,205,214),width=2*S)
    # Row B : convolution -> im2col -> GEMM
    ltext(d,30,380,"(b)  A convolution layer lowered to a matrix multiply (im2col)", mid)
    def grid(x,y,n,cell,fill,title):
        for i in range(n):
            for j in range(n):
                d.rectangle([(x+j*cell)*S,(y+i*cell)*S,(x+(j+1)*cell)*S,(y+(i+1)*cell)*S],
                            fill=fill,outline=BORDER,width=1*S)
        ctext(d,x+n*cell/2,y-16,title,sm)
    grid(70,440,5,26,MEM,"input feature map")
    grid(230,466,2,26,COMPUTE,"filter")
    arrow(d,(300,470),(360,470))
    ctext(d,330,452,"slide",sm)
    # matrices
    def matbox(x,y,w,h,fill,t):
        rrect(d,(x,y,x+w,y+h),fill); ctext(d,x+w/2,y+h/2,t,sm)
    matbox(380,440,150,110,MEM,"patches\nmatrix A\n(im2col)")
    ctext(d,560,495,"×",F(FBLD,22))
    matbox(590,455,90,80,COMPUTE,"weights\nB")
    ctext(d,705,495,"=",F(FBLD,22))
    matbox(730,440,150,110,HILITE,"output\nfeature map")
    rrect(d,(910,440,1120,560),HILITE,border=(200,180,120))
    ctext(d,1015,470,"Convolution ≡ GEMM",mid)
    ctext(d,1015,520,"so both DNN and CNN\nlayers are dense\nmatrix multiplies",sm)
    ltext(d,70,610,"Output[m,n] = Σ Σ Input[m+i, n+j] · Filter[i,j]      (again, multiply-accumulate)",F(FMONO,14))
    ltext(d,70,655,"Key point: across DNNs, CNNs and Transformers the dominant kernel is the",sm)
    ltext(d,70,678,"same — large matrix multiply (GEMM) built from multiply-accumulate (MAC) operations.",sm)
    img=img.resize((W,H),Image.LANCZOS); img.save("figures/fig1_compute.png"); print("fig1 done")

# ---------------------------------------------------------------- figure 2 ---
def fig2():
    W,H=1160,840
    img,d=canvas(W,H)
    mid=F(FBLD,16); reg=F(FREG,14); sm=F(FREG,12.5); tl=F(FBLD,18)
    ctext(d,W/2,30,"Macro-level architecture of a DNN Domain-Specific Architecture (DSA)",tl)
    # off-chip
    rrect(d,(360,70,800,120),IO); ctext(d,580,95,"Off-chip HBM / DRAM  (weights, activations, gradients)",reg)
    # chip border
    rrect(d,(40,160,1120,800),(250,251,253),r=14,border=(120,130,145),bw=2)
    ctext(d,110,180,"DSA chip",F(FBLD,14),fill=(120,130,145))
    # DMA
    rrect(d,(360,200,800,250),CTRL); ctext(d,580,225,"DMA  /  Memory controller",reg)
    arrow(d,(580,120),(580,200),double=True); ctext(d,672,140,"high bandwidth",sm,fill=(110,120,135))
    # control core
    rrect(d,(70,300,300,470),CTRL); ctext(d,185,320,"Control core",mid)
    ctext(d,185,370,"instruction queue,\nscalar core,\nsequencer\n(issues coarse\ntensor instructions)",sm)
    # weight buffer
    rrect(d,(70,520,300,600),MEM); ctext(d,185,560,"Weight buffer\n(on-chip SRAM)",sm)
    # activation/unified buffer
    rrect(d,(70,630,300,730),MEM); ctext(d,185,680,"Activation / unified\nbuffer (SRAM)",sm)
    # PE array
    rrect(d,(400,320,720,620),COMPUTE,border=(180,120,70))
    ctext(d,560,350,"Systolic MAC / PE array",mid)
    # small grid inside
    gx,gy,n,c=448,390,5,38
    for i in range(n):
        for j in range(n):
            d.rectangle([(gx+j*c)*S,(gy+i*c)*S,(gx+(j+1)*c)*S,(gy+(i+1)*c)*S],
                        fill=(255,240,222),outline=(180,120,70),width=1*S)
    ctext(d,560,602,"thousands of MACs — the matrix-multiply engine",sm)
    # accumulators
    rrect(d,(400,660,720,730),MEM); ctext(d,560,695,"Accumulators (wide, FP32)",reg)
    # vector / SFU
    rrect(d,(800,320,1080,620),COMPUTE,border=(180,120,70))
    ctext(d,940,350,"Vector / special-\nfunction unit",mid)
    ctext(d,940,460,"activation (ReLU/GELU),\nnormalisation,\npooling, softmax,\nelement-wise ops",sm)
    # data arrows
    arrow(d,(580,250),(580,320)); ctext(d,540,282,"load",sm,fill=(110,120,135))
    arrow(d,(300,560),(400,470)); ctext(d,330,500,"weights",sm,fill=(110,120,135))
    arrow(d,(300,680),(400,520)); ctext(d,330,620,"activations",sm,fill=(110,120,135))
    arrow(d,(560,620),(560,660)); 
    arrow(d,(720,695),(800,560)); ctext(d,760,640,"partial\nsums",sm,fill=(110,120,135))
    arrow(d,(940,620),(940,660)); 
    rrect(d,(800,665,1080,725),MEM); ctext(d,940,695,"results → back to buffer",sm)
    d.line([(940*S,725*S),(940*S,768*S)],fill=ARROW,width=2*S)
    d.line([(940*S,768*S),(185*S,768*S)],fill=ARROW,width=2*S)
    arrow(d,(185,768),(185,730))
    ctext(d,560,756,"write results back to buffer (loop for the next layer)",sm,fill=(110,120,135))
    img=img.resize((W,H),Image.LANCZOS); img.save("figures/fig2_dsa.png"); print("fig2 done")

# ---------------------------------------------------------------- figure 3 ---
def fig3():
    W,H=980,740
    img,d=canvas(W,H)
    mid=F(FBLD,16); reg=F(FREG,14); sm=F(FREG,12.5); mono=F(FMONO,13); tl=F(FBLD,17)
    ctext(d,W/2,28,"Weight-stationary systolic MAC array (dataflow)",tl)
    n=4; c=96; ox=240; oy=120
    for i in range(n):
        for j in range(n):
            x=ox+j*c; y=oy+i*c
            rrect(d,(x,y,x+c-14,y+c-14),COMPUTE,r=6,border=(180,120,70))
            ctext(d,x+(c-14)/2,y+(c-14)/2-8,"MAC",sm)
            ctext(d,x+(c-14)/2,y+(c-14)/2+12,"w%d%d"%(i,j),mono,fill=(120,70,20))
    # activations in from left
    for i in range(n):
        y=oy+i*c+(c-14)/2
        arrow(d,(120,y),(ox,y)); ctext(d,110,y,"x%d"%i,mono,anchor="rm",fill=(30,90,160))
    # partial sums down
    for j in range(n):
        x=ox+j*c+(c-14)/2
        arrow(d,(x,oy+n*c-14),(x,oy+n*c+40))
        ctext(d,x,oy+n*c+56,"y%d"%j,mono,fill=(30,120,60))
    # internal flow arrows (right and down) subtle
    by=600
    ltext(d,120,by,"• Each weight wᵢⱼ is pre-loaded and held in its cell (weight-stationary).",sm)
    ltext(d,120,by+28,"• Activations xᵢ stream in from the left and move right, one step per clock.",sm)
    ltext(d,120,by+56,"• Partial sums accumulate downward; column j produces output yⱼ.",sm)
    ltext(d,120,by+84,"• Weights are loaded once and reused across many inputs, so off-chip",sm)
    ltext(d,138,by+108,"memory traffic is minimised — data is reused on-chip, not re-fetched.",sm)
    img=img.resize((W,H),Image.LANCZOS); img.save("figures/fig3_systolic.png"); print("fig3 done")

# ---------------------------------------------------------------- figure 4 ---
def fig4():
    W,H=1160,640
    img,d=canvas(W,H)
    mid=F(FBLD,16); reg=F(FREG,14); sm=F(FREG,12.5); tl=F(FBLD,17)
    ctext(d,W/2,28,"Inference (one pass) vs training (three passes)",tl)
    # Inference column
    ltext(d,60,70,"INFERENCE",mid)
    boxes=["Input","Layer 1","Layer 2","…","Output /\nprediction"]
    x=60; y=110; w=150; h=52; gap=22
    prev_b=None
    for i,t in enumerate(boxes):
        rrect(d,(x,y,x+w,y+h),MEM if i in(0,4) else COMPUTE)
        ctext(d,x+w/2,y+h/2,t,reg if i!=3 else F(FBLD,16))
        if prev_b is not None: arrow(d,(x+w/2,prev_b),(x+w/2,y))
        prev_b=y+h
        y+=h+gap
    ltext(d,232,136,"forward",sm); ltext(d,232,154,"pass only",sm)
    rrect(d,(240,220,470,420),HILITE,border=(200,180,120))
    ctext(d,355,250,"Inference",mid)
    ctext(d,355,330,"• one forward pass\n• weights are fixed\n• low precision OK\n  (INT8 / FP8)\n• small memory,\n  low power",sm)
    # Training column
    ltext(d,640,70,"TRAINING",mid)
    tx=640
    rrect(d,(tx,110,tx+430,160),COMPUTE); ctext(d,tx+215,135,"1. Forward pass  (compute output, store activations)",sm)
    arrow(d,(tx+215,160),(tx+215,185))
    rrect(d,(tx,185,tx+430,235),CTRL); ctext(d,tx+215,210,"2. Loss  L = compare(output, target)",sm)
    arrow(d,(tx+215,235),(tx+215,260))
    rrect(d,(tx,260,tx+430,310),COMPUTE); ctext(d,tx+215,285,"3. Backward pass  (gradients, layer by layer)",sm)
    arrow(d,(tx+215,310),(tx+215,335))
    rrect(d,(tx,335,tx+430,385),MEM); ctext(d,tx+215,360,"4. Update weights   W ← W − η·∇W",sm)
    # loop back
    arrow(d,(tx+430,360),(tx+470,360)); 
    d.line([(tx+470)*S,360*S,(tx+470)*S,135*S],fill=ARROW,width=2*S)
    arrow(d,(tx+470,135),(tx+430,135)); ctext(d,tx+455,250,"repeat",F(FREG,11),fill=(110,120,135))
    rrect(d,(tx,430,tx+430,600),HILITE,border=(200,180,120))
    ctext(d,tx+215,458,"Training",mid)
    ctext(d,tx+215,535,"• forward + backward + update  (≈ 3× the compute of inference)\n• must store all activations for the backward pass\n• gradients + optimizer state → large memory\n• needs higher precision (BF16/FP16 compute, FP32 accumulate)",sm)
    img=img.resize((W,H),Image.LANCZOS); img.save("figures/fig4_train_infer.png"); print("fig4 done")

fig1(); fig2(); fig3(); fig4()
print("all figures written")
