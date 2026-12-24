const implemented=[1,2,3,4,5,8,9,11,12,13,14,16,17,19,20,21,22,23,24,25,26,27,28,33,34,35,36,37,38,39,41,42,45,47,51,53,54,56,57,69,92,95,99];
function draw(input,id){
 const rows=input.slice(), groups=uniq(rows.map(r=>r.entity)),dates=uniq(rows.map(r=>r.year)),n=rows.length;
 const unit=rows[0].unit, vals=rows.map(r=>r.value),sum=vals.reduce((a,b)=>a+b,0),max=Math.max(...vals,1),N=groups.length,M=dates.length;
 const palette=['#08776c','#ca663a','#4568ac','#8b4e89','#856d25'],color=i=>palette[i%5];
 const get=(i,j)=>rows.find(r=>r.entity===groups[i]&&r.year===dates[j]).value;
 const label=r=>(N>1?r.entity+' ':'')+(M>1?r.year:'');
 const table=(head,body)=>'<table><tr>'+head.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr>'+body.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table>';
 const plain=()=>table(['Entity','Year',unit,'PDF page'],rows.map(r=>[esc(r.entity),r.year,r.value,esc(r.file)+' · '+r.page]));
 const fallback=reason=>({html:plain(),reason:names[id-1]+' unavailable. '+reason+' Showing cited values'});
 if(!implemented.includes(id))return fallback('This view needs a separate renderer and data schema.');
 if(id===1)return {html:plain()};
 if(id===95)return n===1?{html:'<div style="font:48px Georgia;color:#08776c">'+vals[0]+' <span style="font-size:24px">'+esc(unit)+'</span></div>'}:fallback('Select a single value.');
 if(vals.some(v=>v<0))return fallback('Negative values require a signed scale.');
 if([17,19,9].includes(id)&&M!==2)return fallback('Select two years.');
 if([23,25,26].includes(id)&&(N!==1||M<2))return fallback('Select one series with multiple years.');
 if([13,24,27,28,35,36,37,57].includes(id)&&(N<2||M<2))return fallback('Select several states and years.');
 if([20,51,53,54].includes(id)&&(N<2||M<3))return fallback('Select multiple states over at least three years.');
 if([51,53].includes(id)&&N!==2)return fallback('Select exactly two states.');
 if(id===56&&(N<3||N>8||M!==1))return fallback('Select 3 to 8 states in one year.');
 if([33,34,36,37,38,69,99].includes(id)&&!sum)return fallback('A nonzero total is required.');
 if(n>20&&![2,3,4,8,41,42,45,47].includes(id))return fallback('Narrow the selection to 20 values.');
 let svg='';
 const rect=(x,y,w,h,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'"/>';
 const dot=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
 const text=(x,y,t,anchor='middle')=>'<text x="'+x+'" y="'+y+'" font-size="12" fill="#173d43" text-anchor="'+anchor+'">'+esc(t)+'</text>';
 const path=(d,c,fill='none',w=2)=>'<path d="'+d+'" stroke="'+c+'" stroke-width="'+w+'" fill="'+fill+'"/>';
 const line=(x,y,a,b,c='#d7e2de')=>path('M'+x+' '+y+'L'+a+' '+b,c);
 const X=j=>M===1?245:60+365*j/(M-1),Y=v=>215-170*v/max;
 let legend=groups;
 if([2,3,4,5,8,9,92].includes(id)){
 let head=['State',...dates,...(id===5?['Trend']:id===9?['Change']:id===2?['Total']:[])];
 let body=groups.map((g,i)=>{
 let a=dates.map((_,j)=>get(i,j));
 let cells=a.map(v=>id===4?'<span style="display:block;background:rgba(16,157,132,'+v/max*.65+')">'+v+'</span>':id===8||id===92?1:v);
 if(id===5)cells.push('<svg viewBox="0 0 480 240">'+path('M'+a.map((v,j)=>[X(j),Y(v)]).join('L'),color(i),'none',9)+'</svg>');
 if(id===9)cells.push(a[1]-a[0]);
 if(id===2)cells.push(a.reduce((s,v)=>s+v,0));
 return [esc(g),...cells]});
 if(id===92)return {html:table(['File','Cited PDF pages','Mentions'],uniq(rows.map(r=>r.file)).map(f=>{let a=rows.filter(r=>r.file===f);return [esc(f),uniq(a.map(r=>r.page)).join(', '),'<span style="background:#a4dfcc">'+a.length+'</span>']}))};
 return {html:table(head,body)}
 }
 if([12,14,16,17,21,22].includes(id)){
 let a=id===17?rows.slice(0,N):rows;
 if(id===21&&(!vals.every(Number.isInteger)||max>200))return fallback('Requires integer counts up to 200.');
 a.forEach((r,i)=>{
 let y=18+215*(i+.5)/a.length,x=126+r.value/max*288,c=color(i);
 if(id===22){
 if(n>7)return;
 let rad=96-i*11,theta=5.8*r.value/max;
 svg+=path('M125 '+(120-rad)+'A'+rad+' '+rad+' 0 '+(theta>Math.PI?1:0)+' 1 '+(125+rad*Math.sin(theta))+' '+(120-rad*Math.cos(theta)),c,'none',8)+dot(247,35+i*25,5,c)+text(260,39+i*25,label(r)+' '+r.value,'start');return}
 svg+=text(114,y+4,id===17?r.entity:label(r),'end');
 if(id===21){for(let j=0;j<r.value;j++)svg+=dot(126+j*288/max,y,Math.min(4,120/max),c)}
 else if(id===12)svg+=rect(126,y-8,x-126,16,c);
 else if(id===17){let b=126+get(i,1)/max*288;svg+=line(x,y,b,y)+dot(x,y,6,color(0))+dot(b,y,6,color(1))}
 else svg+=(id===14?line(126,y,x,y,c):'')+dot(x,y,5,c);
 svg+=text(470,y+4,id===17?r.value+' → '+get(i,1):r.value,'end');
 });
 if(id===22&&n>7)return fallback('Limit circular bars to seven values.');
 legend=id===17?dates:[];
 }else if([19,20,23,24,25,26,27,28,57].includes(id)){
 let totals=dates.map((_,j)=>groups.reduce((s,g,i)=>s+get(i,j),0)),acc=dates.map(()=>0);
 svg+=line(60,215,430,215);
 dates.forEach((d,j)=>svg+=text(X(j),236,d)+(id===57?line(X(j),40,X(j),215):''));
 groups.forEach((g,i)=>{
 let bottom=[],top=dates.map((_,j)=>{
 let v=get(i,j),y=Y(v);
 if(id===20)y=42+160*groups.filter((_,k)=>get(k,j)>v).length/(N-1);
 if(id===27||id===28){let scale=170/Math.max(1,...totals),base=215-(id===28?(Math.max(...totals)-totals[j])*scale/2:0)-acc[j]*scale;bottom.push([X(j),base]);y=base-v*scale;acc[j]+=v}
 return [X(j),y]});
 let d='M'+top.join('L');
 if(id===25)d='M'+top[0]+top.slice(1).map(([x,y])=>'H'+x+'V'+y).join('');
 if(id===26)d+='L425 215L60 215Z';
 if(bottom.length)d+='L'+bottom.reverse().join('L')+'Z';
 svg+=path(d,color(i),bottom.length?color(i):id===26?'#c8e8df':'none',3);
 if(!bottom.length)top.forEach(([x,y],j)=>svg+=dot(x,y,4,color(i))+text(x,y-10,id===20?'#'+(1+groups.filter((_,k)=>get(k,j)>get(i,j)).length):get(i,j)))
 });
 }else if([33,34,38,69].includes(id)){
 if(n>10)return fallback('Select at most ten categories.');
 legend=rows.map(r=>label(r)+' '+(100*r.value/sum).toFixed(1)+'%');
 let start=0;
 rows.forEach((r,i)=>{
 let end=start+r.value/sum;
 if(id===38){for(let k=Math.round(start*100);k<Math.round(end*100);k++)svg+=rect(130+k%10*22,10+Math.floor(k/10)*22,20,20,color(i))}
 else if(id===69)svg+=rect(10+460*start,20,460*(end-start),195,color(i));
 else {let point=t=>[240+99*Math.sin(t*2*Math.PI),120-99*Math.cos(t*2*Math.PI)];
 svg+=end-start===1?dot(240,120,99,color(i)):path('M240 120L'+point(start)+'A99 99 0 '+(end-start>.5?1:0)+' 1 '+point(end)+'Z','white',color(i))}
 start=end});
 if(id===34)svg+=dot(240,120,58,'white')+text(240,124,sum);
 }else if([35,36,37].includes(id)){
 let totals=dates.map((_,j)=>groups.reduce((s,g,i)=>s+get(i,j),0)),x=15;
 if(totals.includes(0))return fallback('One period has a zero total.');
 dates.forEach((d,j)=>{let w=id===37?450*totals[j]/sum:450/M,y=215;
 groups.forEach((g,i)=>{let h=185*get(i,j)/(id===35?Math.max(...totals):totals[j]);y-=h;svg+=rect(x,y,w-3,h,color(i))});
 svg+=text(x+w/2,235,d);x+=w});
 }else if([41,42,45,47].includes(id)){
 let a=vals.slice().sort((a,b)=>a-b),pos=v=>35+410*v/max;
 legend=[];svg+=line(35,215,445,215)+text(35,235,0)+text(445,235,max);
 if(id===41){let k=Math.ceil(Math.sqrt(n)),counts=Array(k).fill(0);a.forEach(v=>counts[Math.min(k-1,Math.floor(v*k/max))]++);counts.forEach((v,i)=>{let h=175*v/Math.max(...counts);svg+=rect(35+i*410/k,215-h,410/k-2,h,color(0))+text(35+(i+.5)*410/k,205-h,v)})}
 if(id===42){let [l,q,m,b,h]=[0,.25,.5,.75,1].map(p=>pos(a[Math.round(p*(n-1))]));svg+=line(l,120,h,120,color(0))+rect(q,88,b-q,64,'#9ed8ce')+line(m,88,m,152,color(0))+line(l,105,l,135,color(0))+line(h,105,h,135,color(0))}
 if(id===45)a.forEach((v,i)=>svg+=dot(pos(v),120+24*Math.sin(i*48),4,color(0)));
 if(id===47)svg+=path('M35 215'+a.map((v,i)=>'H'+pos(v)+'V'+(215-180*(i+1)/n)).join('')+'H445',color(0))+text(25,36,'1');
 }else if(id===54){
 let matrix=groups.map((g,i)=>{let a=dates.map((_,j)=>get(i,j)),mean=a.reduce((x,y)=>x+y)/M;return a.map(x=>x-mean)});
 return {html:table(['r',...groups],matrix.map((a,i)=>[esc(groups[i]),...matrix.map(b=>{let r=a.reduce((s,x,j)=>s+x*b[j],0)/(Math.hypot(...a)*Math.hypot(...b));return Number.isFinite(r)?'<span style="display:block;background:rgba('+(r<0?'240,120,70':'30,160,140')+','+Math.abs(r)*.6+')">'+r.toFixed(3)+'</span>':'undefined'})]))}
 }else if([51,53].includes(id)){
 let points=dates.map((d,j)=>[50+360*get(0,j)/max,Y(get(1,j))]);
 svg+=line(50,215,430,215)+line(50,215,50,25)+text(230,236,groups[0])+text(55,18,groups[1]);
 if(id===53)svg+=path('M'+points.join('L'),color(0));
 points.forEach(([x,y],i)=>svg+=dot(x,y,5,color(i))+text(x,y-8,dates[i]));legend=[];
 }else if(id===56){
 let pt=(i,r)=>[240+Math.sin(i*2*Math.PI/N)*r,122-Math.cos(i*2*Math.PI/N)*r];
 groups.forEach((g,i)=>{svg+=line(240,122,...pt(i,93))+text(...pt(i,110),g)});
 svg+=path('M'+vals.map((v,i)=>pt(i,93*v/max)).join('L')+'Z',color(0),'#99daca88');legend=[];
 }else{
 if(id===99)rows.sort((a,b)=>b.value-a.value);
 let w=440/n,total=0,d='M20 215';
 svg+=line(20,215,460,215);
 rows.forEach((r,i)=>{
 let x=20+w*i,h=165*r.value/(id===39?sum||1:max),y=215-h-(id===39?165*total/(sum||1):0);
 total+=r.value;d+='L'+(x+w/2)+' '+(215-185*total/sum);
 svg+=rect(x+3,y,w-6,h,color(id===13?i%N:0))+text(x+w/2,y-8,r.value)+text(x+w/2,235,id===13?r.year:label(r));
 });
 if(id===99)svg+=path(d,color(1))+text(445,18,'100%');
 if(id!==13)legend=[];
 }
 return {html:'<svg viewBox="0 0 480 250" role="img" aria-label="'+esc(names[id-1])+'">'+svg+'</svg>'+legend.map((g,i)=>'<span style="color:'+color(i)+'">● '+esc(g)+'</span> ').join('')};
}
