const {createApp} = Vue
const draftKey='studio.edit.v1'
const needsReview=s=>['review_needed','awaiting_clip'].includes(s.status)
const matchText=(value,query)=>String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/đ/g,'d').includes(query.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/đ/g,'d').trim())
const blank = () => ({
  title:'', premise:'', account_id:null, account_failover:false, target_seconds:180, clip_seconds:5, aspect:'16:9', bgm:'', characters:[], scenes:[],
  voice:{mode:'original',language:'vi',gender:'female',tone:'ấm áp',speed:165,bed:20,file:''},
  style:{preset:'Điện ảnh',visual:'Cinematic film photography, 35mm anamorphic lens',palette:'Teal shadows, warm tungsten lights',motion:'Slow dolly, natural expressions',forbidden:'No face morphing, wardrobe changes, harsh jump cuts or watermarks'}
})
const labels = {preparing:'Đang chuẩn bị',submitted:'Đã bắt đầu gửi',receiving:'Chờ tải MP4',checking:'Kiểm tra MP4',awaiting_clip:'Kiểm tra lịch sử Muse',planning:'Đang viết kịch bản',chat_connected:'Đã nhận diện Chat',paused:'Đã tạm dừng',pending:'Đang chờ',running:'Đang tạo',queued:'Trong hàng đợi',draft:'Bản nháp',done:'Hoàn tất',review_needed:'Cần duyệt',review:'Cần duyệt',error:'Lỗi',exporting:'Đang xuất',ready:'Sẵn sàng',manual:'Đang mở',busy:'Đang bận',need_login:'Cần đăng nhập',paused_action:'Tạm dừng',cooldown:'Đang nghỉ',interrupted:'Gián đoạn'}
async function api(path,body) {
  const options = body === undefined ? {} : {method:'POST',headers:{'X-Studio':'1'},body}
  if (body !== undefined && !(body instanceof File)) {
    options.headers['Content-Type']='application/json'
    options.body=JSON.stringify(body)
  }
  const res = await fetch('/api/'+path,options)
  const data=await res.json()
  if(!res.ok){
    const message=Array.isArray(data.detail)?data.detail.map(e=>{
      const [,field,i,key]=e.loc
      const name={duration:'Thời lượng',action:'Hành động',name:'Tên nhân vật',chapter:'Chương',title:'Tên phim',dialogue:'Lời đọc'}
      const label=field==='scenes'?'Cảnh '+(i+1):field==='characters'?'Nhân vật '+(i+1):''
      return [label,name[key||field]||key||field,e.msg].filter(Boolean).join(' · ')
    }).join(' / '):data.detail
    throw Object.assign(Error(message||'Không xử lý được yêu cầu.'),{status:res.status})
  }
  return data
}
createApp({
 data:()=>({tabs:['Tổng quan','Kịch bản','Nhân vật & phong cách','Tài khoản','Dựng & duyệt','Hướng dẫn'],
 icons:['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M3 4h18v16H3z M3 9h18 M8 4v5 M16 4v5 M10 13l4 2-4 2z','M4 4h16v16H4z M4 16l5-5 4 4 3-3 4 4 M14 8h1','M15 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M3 21a8 7 0 0 1 16 0 M20 5v6 M17 8h6','M3 5h18v14H3z M10 9l5 3-5 3z','M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1v14'],
 dirty:false,draftState:'',conflict:false,reviewPlan:null,notice:'',undoScene:null,
 projectQuery:'',projectFilter:'',sceneQuery:'',sceneFilter:'',reviewPage:1,
 guide:null,guideError:false,loadingGuide:false,
 tab:1,p:blank(),state:{accounts:[],projects:[],jobs:[],events:[]},probeResults:{},storageInfo:null,eventQuery:'',extraEvents:null,hasMoreEvents:true,labels,
 presets:visualPresets,genres:Object.keys(stories),genre:'',subject:'',ideas:[],showIdeas:false,
 previewText:'Một buổi sáng, hành trình mới bắt đầu.',sampleUrl:'',storyAccount:null,writing:false,drag:null,expanded:0,account:'',error:'',busy:false,online:false,
 styleFields:{visual:'Hình ảnh & ống kính',palette:'Màu sắc & ánh sáng',motion:'Chuyển động',forbidden:'Điều cần tránh'},
 fields:{title:'Tên cảnh',location:'Bối cảnh',time:'Thời điểm',camera:'Góc máy',emotion_start:'Cảm xúc đầu',emotion_end:'Cảm xúc cuối',dialogue:'Lời thoại'},
 castFields:{name:'Tên nhân vật',visual:'Đặc điểm nhận diện',wardrobe:'Trang phục',voice:'Giọng nói & cảm xúc'}}),
 computed:{
   visibleProjects(){
     return this.state.projects.filter(p=>(!this.projectFilter||this.projectFilter===p.status)&&matchText(p.title,this.projectQuery))
   },
   attention(){return this.p.scenes.filter(needsReview).length},
   reviewScenes(){
     return this.p.scenes.filter(s=>{
       const state=this.sceneFilter==='review'?needsReview(s):!this.sceneFilter||this.sceneFilter===s.status
       return state&&(!this.sceneQuery.trim()||String(s.pos)===this.sceneQuery.trim()||matchText([s.title,s.action,s.dialogue].join(' '),this.sceneQuery))
     })
   },
   pageCount(){return Math.max(1,Math.ceil(this.reviewScenes.length/12))},
   pageScenes(){return this.reviewScenes.slice((this.reviewPage-1)*12,this.reviewPage*12)},
   projectSummary(){
     const count=this.p.scenes.length||this.plannedCount
     const length=this.p.scenes.length?this.total:this.p.target_seconds
     return (count?count+' cảnh':'Chưa chia cảnh')+' · '+(length?this.clock(length):'Theo kịch bản')+' · '+this.p.aspect
   },
   sceneFields(){
     const {dialogue,...rest}=this.fields
     return this.p.voice.mode==='original'?this.fields:rest
   },
   assigned(){return this.state.accounts.find(a=>a.id===this.p.account_id)},
   activeJobs(){return this.state.jobs.filter(j=>j.finished==null)},
   locked(){return ['queued','exporting'].includes(this.p.status)||this.p.scenes.some(s=>s.status==='running')},
   writers(){return this.state.accounts.filter(a=>a.status==='chat_connected')},
   plannedCount(){
     const {target_seconds:t,clip_seconds:d}=this.p
     return t>=15&&t<=600&&d>=1&&d<=60 ? Math.ceil(t/d) : 0
   },
   total(){
     const scenes=this.p.scenes
     const seconds=scenes.reduce((a,s,i)=>a+Number(s.duration)-(i?({fade:.625,dissolve:5/24}[s.transition]||0):0),0)
     const raw=scenes.reduce((sum,s)=>sum+Number(s.duration),0)
     const goal=this.p.target_seconds
     return goal&&raw-(scenes.at(-1)?.duration||0)<goal ? Math.min(goal,seconds) : seconds
   },
   finished(){return this.p.scenes.filter(s=>s.status==='done').length},
   mismatch(){return this.p.scenes.length&&this.p.target_seconds&&Math.abs(this.total-this.p.target_seconds)>.5},
   ready(){return this.state.accounts.filter(a=>a.status==='ready').length},
   names(){return this.p.characters.map(c=>c.name.trim()).filter(Boolean)}
 },
 watch:{
   p:{deep:true,handler(next,prev){
     if(next===prev&&!this.locked)this.trackEdit()
   }},
   sceneFilter(){this.reviewPage=1},
   sceneQuery(){this.reviewPage=1},
   pageCount(n){this.reviewPage=Math.min(n,this.reviewPage)}
 },
 methods:{
   trackEdit(){
     this.dirty=true
     this.draftState='Chưa lưu'
     clearTimeout(this.draftTimer)
     this.draftTimer=setTimeout(()=>this.cacheDraft(),450)
   },
   cacheDraft(){
     if(!this.dirty||this.locked)return
     try{
       sessionStorage.setItem(draftKey,JSON.stringify(this.p))
       this.draftState='Đã giữ tạm trong tab'
     }catch{this.draftState='Chưa lưu · Hãy bấm Lưu nháp'}
   },
   resetEdits(){
     clearTimeout(this.draftTimer)
     this.dirty=false
     this.draftState=''
     this.conflict=false
     this.undoScene=null
     try{sessionStorage.removeItem(draftKey)}catch{this.draftState='Không thể xóa bản tạm trong tab'}
   },
   flash(text){
     this.notice=text
     clearTimeout(this.noticeTimer)
     this.noticeTimer=setTimeout(()=>this.notice='',3600)
   },
   goTo(id){
     if(typeof document==="undefined")return
     this.$nextTick(()=>document.getElementById(id)?.scrollIntoView({block:'start'}))
   },
   resetReview(){
     this.sceneQuery=''
     this.sceneFilter=''
     this.reviewPage=1
   },
   async selectTab(index){
     this.tab=index
     window.scrollTo(0,0)
     if(index!==5||this.loadingGuide)return
     this.loadingGuide=true
     this.guideError=false
     try{this.guide=await api('guide')}
     catch{this.guideError=true}
     finally{this.loadingGuide=false}
   },
   jumpTo(id){
     const target=document.getElementById('guide-'+id)
     if(target){
       target.focus({preventScroll:true})
       target.scrollIntoView({block:'start'})
     }
   },
   guideLink(event){
     const link=event.target.closest('a')
     if(!link)return
     if(link.hash){
       event.preventDefault()
       this.jumpTo(link.hash.slice(1))
     }else if(link.href==='http://127.0.0.1:8000/'){
       event.preventDefault()
       this.selectTab(0)
     }
   },
   suggest(){
     this.showIdeas=true
     this.ideas=newIdeas(this.genre,this.subject,this.ideas)
   },
   useIdea(idea){
     if(this.p.scenes.length||this.p.premise.trim()||this.p.id||this.p.characters.length){
       if(!confirm('Mở ý tưởng này trong dự án mới? Các chỉnh sửa chưa lưu sẽ mất.'))return
       const {style,voice,aspect,target_seconds,clip_seconds}=this.p
       this.resetEdits()
       this.resetReview()
       this.p={...blank(),style,voice,aspect,target_seconds,clip_seconds}
     }
     this.p.title=idea.title
     this.trackEdit()
     this.p.premise=idea.lines.join('\n')
     this.showIdeas=false
   },
   applyStyle(key){
     if(!key){this.p.style.preset='';this.tab=2;return}
     const [visual,palette,motion]=visualPresets[key]
     Object.assign(this.p.style,{preset:key,visual,palette,motion})
   },
   listen(text){
     this.act(async()=>{
       const res=await fetch('/api/voice/preview',{method:'POST',headers:{'X-Studio':'1','Content-Type':'application/json'},
         body:JSON.stringify({voice:this.p.voice,text})})
       if(!res.ok)throw Error('Không tạo được giọng thử. Kiểm tra eSpeak NG và lời đọc (1–600 ký tự).')
       if(this.sampleUrl)URL.revokeObjectURL(this.sampleUrl)
       this.sampleUrl=URL.createObjectURL(await res.blob())
       await this.$nextTick()
       await this.$refs.preview.play()
     })
   },
   clock(seconds){
     const n=Math.round(seconds||0)
     return Math.floor(n/60)+':'+String(n%60).padStart(2,'0')
   },
   async refresh(force=false){
     const last=this.state.events[0]?.id
     this.state=await api('state')
     this.online=true
     const current=this.state.projects.find(r=>r.id===this.p.id)
     if(!this.dirty&&this.locked&&(force||last!==this.state.events[0]?.id||current?.status!==this.p.status||current?.done!==this.finished)){
       const id=this.p.id, updated=await api('projects/'+id)
       if(this.p.id===id&&(force||!this.busy)) this.p=updated
     }
   },
   async act(fn){
     if(this.busy)return
     this.busy=true
     this.error=''
     try{
       await fn()
       try{await this.refresh(true)}catch{this.online=false}
     }catch(e){
       this.conflict=e.status===409
       this.error=e.message
     }finally{this.busy=false}
   },
   open(id,tab=4){
     if(this.dirty&&id&&this.p.id===id){this.selectTab(1);return}
     if(this.dirty&&!confirm('Mở dự án khác sẽ bỏ phần đang sửa trong tab. Tiếp tục?'))return
     this.act(async()=>{
       this.p=id?await api('projects/'+id):blank()
       this.resetEdits()
       this.resetReview()
       this.showIdeas=false
       this.expanded=0
       this.selectTab(tab)
     })
   },
   removeScene(i){
     this.undoScene={index:i,scene:this.p.scenes.splice(i,1)[0]}
     this.expanded=Math.min(i,this.p.scenes.length-1)
   },
   restoreScene(){
     if(!this.undoScene)return
     this.p.scenes.splice(this.undoScene.index,0,this.undoScene.scene)
     this.expanded=this.undoScene.index
     this.undoScene=null
   },
   validateScenes(){
     const names=this.p.characters.map(c=>c.name.trim())
     if(names.some(n=>!n)||new Set(names).size!==names.length){
       this.selectTab(2)
       throw Error('Đặt tên riêng cho từng nhân vật trước khi lưu.')
     }
     const index=this.p.scenes.findIndex((s,i)=>!s.action.trim()||!Number.isInteger(s.duration)||s.duration<1||s.duration>60||
         !Number.isInteger(s.chapter)||s.chapter<1||s.chapter>999||(i&&s.chapter<this.p.scenes[i-1].chapter))
     if(index>=0){
       this.selectTab(1)
       this.expanded=index
       this.goTo('shot-'+index)
       throw Error('Cảnh '+(index+1)+' cần hành động, thời lượng 1–60 giây và số chương theo thứ tự tăng dần hoặc bằng nhau.')
     }
   },
   async split(muse=false){
     if(!this.p.premise.trim()) throw Error('Nhập ý tưởng hoặc kịch bản trước.')
     const {clip_seconds:d,target_seconds:t}=this.p
     if(!Number.isInteger(d)||d<1||d>60) throw Error('Mỗi cảnh cần từ 1 đến 60 giây.')
     if(t!==null&&(!Number.isInteger(t)||!this.plannedCount)) throw Error('Thời lượng phim cần từ 15 đến 600 giây.')
     if(this.p.scenes.length&&!confirm('Chia lại sẽ thay danh sách cảnh đang chỉnh sửa. Tiếp tục?'))return
     const aid=this.writers.length===1?this.writers[0].id:this.storyAccount
     if(muse&&!this.writers.some(a=>a.id===aid))throw Error('Chọn tài khoản đã nhận diện Chat.')
     if(muse&&!confirm('Gửi ý tưởng và tên nhân vật đến Muse Chat để viết '+this.plannedCount+' cảnh qua '+Math.ceil(this.plannedCount/10)+' tin nhắn? Có thể tiêu hao hạn mức. Chưa tạo video.'))return
     this.writing=muse
     try{
       this.p.scenes=await api(muse?'plan/muse/'+aid:'plan',{premise:this.p.premise,names:this.names,duration:d,target_seconds:t,voice:this.p.voice})
       if(!muse&&!this.state.planner&&['local','muse'].includes(this.p.voice.mode)){
         const lines=this.p.premise.split(/\n+/).map(t=>t.trim()).filter(Boolean)
         let start=0
         for(const line of lines){
           const i=this.p.scenes.findIndex((s,j)=>j>=start&&(s.action.startsWith(line)||s.action.startsWith('Ý tưởng xuyên suốt: '+line)))
           if(i<0)continue
           const words=line.split(/\s+/)
           let offset=0
           for(let j=i;j<this.p.scenes.length&&offset<words.length;j++){
             const shot=this.p.scenes[j]
             if(j>i&&!shot.action.includes(line))break
             const limit=Math.max(1,Math.floor(shot.duration*1.9))
             shot.dialogue=words.slice(offset,offset+limit).join(' ')
             offset+=limit
             start=j+1
           }
           if(offset<words.length)this.p.scenes[start-1].dialogue+=' '+words.slice(offset).join(' ')
         }
       }
     }finally{this.writing=false}
     this.undoScene=null
     this.expanded=0
   },
   divide(){this.act(async()=>{
     const old=this.p.scenes
     await this.split()
     if(old!==this.p.scenes){this.goTo('shots');this.flash('Đã chia '+this.p.scenes.length+' cảnh')}
   })},
   add(){this.p.scenes.push({chapter:this.p.scenes.at(-1)?.chapter||1,title:'',action:'',characters:this.names,location:'',time:'',emotion_start:'neutral',emotion_end:'neutral',camera:'',dialogue:'',duration:this.p.clip_seconds,transition:'cut',bridge:'none',extend:false});this.expanded=this.p.scenes.length-1;this.goTo('shot-'+this.expanded)},
   move(from,to){
     if(from==null||to<0||to>=this.p.scenes.length)return
     this.p.scenes.splice(to,0,this.p.scenes.splice(from,1)[0])
     this.drag=null;this.expanded=to
   },
   save(run,copy=false){
     this.act(async()=>{
       if(!this.p.scenes.length) await this.split()
       this.validateScenes()
       if(this.p.voice.mode==='local'&&!this.p.scenes.some(s=>s.dialogue.trim()))throw Error('Nhập lời đọc ở ít nhất một cảnh hoặc chọn giọng khác.')
       if(this.p.voice.mode==='file'&&!this.p.voice.file)throw Error('Chọn tệp giọng đọc trước khi lưu.')
       this.p.title ||= this.p.premise.trim().slice(0,60)||'Phim chưa đặt tên'
       const target=this.p.id&&!copy?'&pid='+this.p.id+'&revision='+this.p.revision:''
       const info=await api('projects?preview=true'+target,this.p)
       if(run||info.reset.length||this.mismatch){
         this.reviewPlan={...info,target,run,copy}
         await this.$nextTick()
         this.$refs.planDialog.showModal()
       }else await this.commitPlan({target,run,copy})
     })
   },
   async commitPlan({target,run,copy}){
     const data=copy?{...this.p,title:this.p.title.slice(0,128)+' (bản sao)'}:this.p
     this.p=await api('projects?run='+run+target,data)
     this.resetEdits()
     this.resetReview()
     this.selectTab(4)
     this.flash(run?'Đã cập nhật hàng đợi':'Đã lưu dự án trên máy')
   },
   confirmPlan(){
     const plan=this.reviewPlan
     this.$refs.planDialog.close()
     this.reviewPlan=null
     if(plan.resume)this.control('run')
     else this.act(()=>this.commitPlan(plan))
   },
   async reviewRun(){
     if(this.busy||this.locked||this.dirty)return
     const pending=this.p.scenes.filter(s=>s.status==='pending').length
     this.reviewPlan={run:true,resume:true,pending,kept:this.finished,reset:[]}
     await this.$nextTick()
     this.$refs.planDialog.showModal()
   },
   importClip(event,s){
     const file=event.target.files[0]
     event.target.value=''
     if(!file)return
     if(file.size>256*1024**2){this.error='MP4 vượt 256 MiB.';return}
     if(!confirm('Dùng MP4 này cho cảnh '+s.pos+'? Studio kiểm tra trên máy và tiếp tục hàng đợi nếu dự án đang cần duyệt.'))return
     this.sceneFile('clip',s,file)
   },
   sceneFile(action,s,body={}){
     this.act(async()=>{
       const path='projects/'+this.p.id
       await api(path+'/'+action+'/'+s.id,body)
       this.p=await api(path)
     })
   },
   receive(s){
     if(confirm('Mở lại cuộc trò chuyện cũ trong tab Muse vừa khởi chạy và bấm tải MP4. Studio sẽ nhận file, không gửi prompt mới.')){
       this.sceneFile('receive',s)
     }
   },
   control(action,s,account,failover){
     let body={}
     if(action==='assign'){
       const payload={account_id:account?Number(account):null}
       if(typeof failover==='boolean')payload.account_failover=failover
       this.act(async()=>{
         const result=await api('projects/'+this.p.id+'/assign',payload)
         this.p=result
       })
       return
     }
     if(action==='audio'){
       if(!confirm('Chỉ lưu lời đọc, giọng và nhạc nền. Các chỉnh sửa hình ảnh và kịch bản khác chưa lưu sẽ mất. Xuất lại từ clip cũ?'))return
       body={voice:this.p.voice,bgm:this.p.bgm,ids:this.p.scenes.map(s=>s.id),lines:this.p.scenes.map(s=>s.dialogue)}
     }
     if(action==='retry'){
       if(s.status==='awaiting_clip'&&!confirm('Muse có thể đã tạo clip. Chỉ gửi lại nếu đã kiểm tra lịch sử. Đồng ý dùng lượt tạo mới?'))return
       const text=prompt('Sửa prompt và tạo lại từ cảnh này đến hết chương',s.action)
       if(!text)return
       body.action=text
     }
     if(['audio','run','retry','approve'].includes(action))body.revision=this.p.revision
     this.act(async()=>{
       this.p=await api('projects/'+this.p.id+'/'+action+'?sid='+(s?.id||0),body)
       this.resetEdits()
     })
   },
   loadEvents(more){
     const offset=more?(this.extraEvents!==null?this.extraEvents.length:this.state.events.length):0
     const limit=more?60:100
     const params=new URLSearchParams({limit:String(limit),offset:String(offset)})
     if(this.eventQuery.trim())params.set('q',this.eventQuery.trim())
     this.act(async()=>{
       const rows=await api('events?'+params.toString())
       this.hasMoreEvents=rows.length===limit
       if(more){
         const base=this.extraEvents!==null?this.extraEvents:this.state.events
         this.extraEvents=[...base,...rows]
       }else{
         this.extraEvents=rows
       }
     })
   },
   cleanupStorage(dryRun){
     if(!dryRun&&!confirm('Xóa '+this.storageInfo.count+' file không còn được dùng và cũ hơn 1 giờ? Hành động này không thể hoàn tác.'))return
     this.act(async()=>{
       const res=await api('storage/cleanup',{dry_run:dryRun})
       this.storageInfo=dryRun?res:null
       if(!dryRun)this.flash('Đã dọn '+res.deleted+' file rác ('+(res.bytes/1048576).toFixed(1)+' MiB).')
     })
   },
   probeAccount(a){
     this.act(async()=>{
       this.probeResults={...this.probeResults,[a.id]:await api('accounts/'+a.id+'/probe',{})}
     })
   },
   safeMuseUrl(url){
     try{
       const u=new URL(url)
       return u.protocol==='https:'&&(u.hostname==='muse.ai'||u.hostname.endsWith('.muse.ai'))?u.href:''
     }catch{return ''}
   },
   accountAction(a,action){
     if(action==='enable_chat'){
       const queue=this.state.projects.filter(r=>r.status==='queued'&&(!r.account_id||r.account_id===a.id))
       const list=queue.map(r=>r.title+' ('+(r.total-r.done)+' cảnh còn lại)').join('\n')
       if(!confirm('Cho phép gửi prompt và ảnh vào Muse Chat? Các dự án đang chờ dùng tài khoản này hoặc chọn tự động có thể chạy và có thể tiêu hao hạn mức.\n'+list))return
     }
     if(action==='delete'&&!confirm('Gỡ tài khoản khỏi danh sách? Profile vẫn được giữ trên máy.'))return
     this.act(async()=>{await api('accounts/'+a.id+'/'+action,{})})
   },
   addAccount(){this.act(async()=>{await api('accounts',{label:this.account});this.account=''})},
   upload(event,c,voice=false){
     const files=Array.from(event.target.files)
     event.target.value=''
     this.act(async()=>{for(const file of files){
       const name=await api('upload/'+file.name.split('.').pop().toLowerCase(),file)
       if(c)c.refs.push(name);else if(voice)this.p.voice.file=name;else this.p.bgm=name
     }})
   },
   rename(old,name){
     for(const s of this.p.scenes)s.characters=s.characters.flatMap(n=>n===old?(name?[name]:[]):[n])
   },
   time(n){return new Date(n*1000).toLocaleTimeString('vi-VN')}
 },
 mounted(){
   try{
     const draft=JSON.parse(sessionStorage.getItem(draftKey))
     if(draft&&Array.isArray(draft.scenes)&&draft.voice&&draft.style){
       this.p=draft
       this.dirty=true
       this.draftState='Đã khôi phục bản tạm'
       this.flash('Đã khôi phục nội dung đang sửa trong tab này.')
     }
   }catch{this.draftState='Không đọc được bản tạm'}
   window.addEventListener('pagehide',this.cacheDraft)
   window.addEventListener('keydown',event=>{
     if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='s'&&[1,2].includes(this.tab)){
       event.preventDefault()
       if(!this.busy&&!this.locked&&!this.reviewPlan){
         document.activeElement?.blur()
         this.save(false)
       }
     }
   })
   if(location.hash==='#huong-dan')this.selectTab(5)
   const poll=async()=>{
     try{if(!this.busy)await this.refresh()}catch{this.online=false}
     setTimeout(poll,2500)
   }
   poll()
 }
}).mount('#studio')
