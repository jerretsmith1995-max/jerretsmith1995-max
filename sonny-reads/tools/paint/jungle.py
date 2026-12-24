# the forest behind the T. rex, and the leaves in front, in the storybook style
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from t1 import *
ref=Image.open(os.environ['PAINT_ART']+'/bg-valley.webp').convert('RGB');ref=ref.crop((0,0,ref.width,ref.width));O=S+'art_orig/';p=make('lineart',.55);p.set_ip_adapter_scale(.4)
def go(i,pr,st,cs,o,sd):
    l=Image.fromarray(cv2.Canny(cv2.GaussianBlur(np.array(i.convert('L')),(0,0),1.6),18,60)).convert('RGB');t=time.time()
    with torch.autocast('cpu',dtype=torch.bfloat16):
        p(prompt=pr,negative_prompt='text, watermark, photo, blurry, people, animal, dinosaur, dragon, creature, belly',image=i,control_image=l,strength=st,num_inference_steps=9,guidance_scale=1.6,controlnet_conditioning_scale=cs,ip_adapter_image=ref,generator=torch.Generator().manual_seed(sd)).images[0].save(S+'paint/out/'+o);print(o,round(time.time()-t),flush=True)
j=Image.open(O+'jungle.webp').convert('RGB').resize((640,728),3)
for sd in(3,11):go(j,'misty prehistoric jungle at moonlit twilight, giant ferns and tall palm trees, glowing golden light rays, fireflies, hand painted anime storybook background, ink line art, rich detail',.72,.5,f'jungleb_s{sd}.png',sd)
