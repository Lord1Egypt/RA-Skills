function makeField(mode){
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(45,RATIO,.1,50);camera.position.z=6;
 const n=mode==='pulse'?7600:5600,p=new Float32Array(n*3),colors=p.slice(),geo=new THREE.BufferGeometry();
 const a=new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--a').trim()),b=new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--b').trim());
 for(let i=0;i<n;i++)a.clone().lerp(b,mode==='pulse'?i/n:i%2).toArray(colors,i*3);
 geo.setAttribute('position',new THREE.BufferAttribute(p,3));geo.setAttribute('color',new THREE.BufferAttribute(colors,3));
 const cloud=new THREE.Points(geo,new THREE.PointsMaterial({size:mode==='pulse'?.033:.029,vertexColors:true,opacity:.85,transparent:true,depthWrite:false}));cloud.frustumCulled=false;scene.add(cloud);let t=0;
 return {scene,camera,update(dt){t+=dt;let aspect=Math.min(1,RATIO/1.78);cloud.position.x=RATIO*1.08;cloud.scale.setScalar(aspect);for(let i=0;i<n;i++){
 let u=i/n,m=3*i;
 if(mode==='pulse'){let v=i%100/100,q=Math.floor(i/100)/76,theta=v*6.283185,r=.36+q*1.24+.12*Math.cos(7*theta+t*1.8+q*6)+.12*Math.sin(q*12+t);p[m]=Math.cos(theta)*r;p[m+1]=Math.sin(theta)*r*.91;p[m+2]=.32*Math.cos(q*10+t)}
 else {let theta=10*u+t*.54+Math.PI*(i%2),r=i%7===0?(i%101)/101:.86+.1*Math.sin(i*318);p[m]=Math.cos(theta)*r+1.64*(u-.5);p[m+1]=3.38*(u-.5)-.44*Math.cos(theta)*r;p[m+2]=Math.sin(theta)*r}
 }geo.attributes.position.needsUpdate=true;cloud.rotation.z=smx*.08;}};
}
