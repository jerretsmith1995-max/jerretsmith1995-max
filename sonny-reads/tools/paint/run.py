# paints a list of jobs: python run.py jobs.json   (name, src, prompt, st, cs, size, seeds[, ip])
import sys,json
from t1 import *
J=json.load(open(sys.argv[1]));p=make('lineart',.55)
NEG='text, letters, watermark, signature, photo, blurry, extra limbs, scary, deformed, human'
with torch.autocast('cpu',dtype=torch.bfloat16):
    for j in J:
        for sd in j['seeds']:
            o=S+f"paint/out/{j['name']}_s{sd}.png"
            if os.path.exists(o):continue
            t=time.time();rgb,a=prep(j['src'],j.get('size',512),j.get('pad',.06),like=j.get('like'));l=line(rgb,a);p.set_ip_adapter_scale(j.get('ip',.5))
            im=p(prompt=j['prompt']+', hand painted anime storybook illustration, ink line art, soft rim light, detailed painted texture, plain dark purple background',negative_prompt=j.get('neg',NEG),image=rgb,control_image=l,strength=j.get('st',.6),num_inference_steps=j.get('n',9),guidance_scale=1.6,controlnet_conditioning_scale=j.get('cs',.8),ip_adapter_image=ref,generator=torch.Generator().manual_seed(sd)).images[0]
            im.save(o);print(j['name'],sd,round(time.time()-t,1),flush=True)
