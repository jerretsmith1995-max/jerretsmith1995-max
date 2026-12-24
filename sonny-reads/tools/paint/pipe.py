import os
import torch,time,os,sys,glob
torch.set_num_threads(int(os.environ.get('TH','4')))
os.environ['HF_HUB_OFFLINE']='1'
from diffusers import StableDiffusionControlNetImg2ImgPipeline as P,ControlNetModel,LCMScheduler
from PIL import Image
S=os.environ['PAINT_WORK']+'/';C=S+'hf'
def make(cn='lineart',ip=.5):
    r={'lineart':'lllyasviel/control_v11p_sd15s2_lineart_anime','tile':'lllyasviel/control_v11f1e_sd15_tile'}
    nets=[]
    for c in cn.split('+'):
        try:nets.append(ControlNetModel.from_pretrained(r[c],variant='fp16',torch_dtype=torch.float32,cache_dir=C))
        except Exception:nets.append(ControlNetModel.from_pretrained(r[c],variant='fp16',use_safetensors=False,torch_dtype=torch.float32,cache_dir=C))
    p=P.from_pretrained('Lykon/dreamshaper-8',controlnet=nets if len(nets)>1 else nets[0],variant='fp16',torch_dtype=torch.float32,safety_checker=None,cache_dir=C)
    p.scheduler=LCMScheduler.from_config(p.scheduler.config)
    p.load_lora_weights('latent-consistency/lcm-lora-sdv1-5',weight_name='pytorch_lora_weights.safetensors',cache_dir=C);p.fuse_lora()
    if ip:p.load_ip_adapter('h94/IP-Adapter',subfolder='models',weight_name='ip-adapter-plus_sd15.safetensors',cache_dir=C);p.set_ip_adapter_scale(ip)
    p.set_progress_bar_config(disable=True);return p
