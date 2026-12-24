import os
import json
S=os.environ['PAINT_WORK']+'/paint/'
D=dict(a='friendly green alligator with scales and little teeth',b='cute purple bat with leathery wings and soft fur',c='cute orange tabby cat with stripes, whiskers and curly tail',d='cute teal long neck dinosaur with scales and yellow back plates',e='cute blue elephant with big ears and wrinkly trunk',f='cute bright green frog with smooth spotted skin',g='cute brown gorilla with shaggy fur and long arms',h='cute pink hippo with tiny ears',i='cute green iguana with spikes and scales',j='cute pink glowing jellyfish with wavy tentacles',k='cute tan kangaroo with soft fur, big ears and long tail',l='cute golden lion with fluffy orange mane',m='cute purple furry monster with yellow horns',n='little ninja in dark blue cloth wraps with a red headband',o='cute orange octopus with curly tentacles and suckers',p='cute black and white penguin with red bow tie',q='cute yellow duck with soft feathers and orange beak',r='cute shiny blue metal robot with rivets and antenna',s='cute green snake with scales and spots',t='cute green tyrannosaurus rex dinosaur with scales and sharp little teeth',u='white rocket ship with red fins and flames',v='erupting volcano of brown rock with glowing orange lava',w='cute blue whale with water spout and striped belly',x='cute orange fox with fluffy white tipped tail',y='shiny pink yo-yo toy with string',z='cute zebra with black and white stripes')
J=[]
for sd in (3,11,27):
    for k,v in D.items():J.append(dict(name=k,src=S+f'in/{k}.png',prompt=f'{v}, big round eyes',st=.6,cs=.85,size=640,seeds=[sd]))
G='cute fluffy purple monster with curved yellow horns, big round white eyes, white teeth'
J=[dict(name='grumble1',src=S+'in/grumble1.png',prompt=G+', open mouth smile, pink tongue',size=640,seeds=[3,11,27,40],st=.6)]+J
json.dump(J,open(S+'letters.json','w'));print(len(J))
