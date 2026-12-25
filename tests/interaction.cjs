const fs=require('node:fs')
const assert=require('node:assert/strict')
const {JSDOM}=require('../frontend/node_modules/jsdom')
const html=fs.readFileSync('frontend/index.html','utf8')
const scripts=['node_modules/vue/dist/vue.global.prod.js','creative.js','app.js'].map(f=>fs.readFileSync('frontend/'+f,'utf8'))
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const scenes=Array.from({length:36},(_,i)=>({id:i+1,pos:i+1,chapter:1,action:'Hành động '+(i+1),duration:5,
  characters:[],dialogue:'',transition:'cut',bridge:'none',status:i===23?'awaiting_clip':'pending'}))

async function test(){
 let saved,posts=0,conflict=false
 const state={projects:[{id:1,title:'Đồi chè',status:'review',done:0,total:36}],jobs:[],events:[],accounts:[]}
 let w,d
 function mount(cache){
   w=new JSDOM(html,{url:'http://localhost:8000',runScripts:'outside-only'}).window
   d=w.document
   if(cache)w.sessionStorage.setItem('studio.edit.v1',cache)
   w.scrollTo=()=>{}
   w.HTMLElement.prototype.scrollIntoView=()=>{}
   w.HTMLDialogElement.prototype.showModal=function(){this.open=true}
   w.HTMLDialogElement.prototype.close=function(){this.open=false}
   w.confirm=()=>true
   w.fetch=async (url,opts)=>{
     let data
     if(url==='/api/state')data=state
     else if(url==='/api/plan')data=scenes
     else if(url.startsWith('/api/projects?preview=true')){
       if(conflict)return Response.json({detail:'Dự án đã thay đổi'},{status:409})
       data={kept:0,pending:36,reset:[]}
     }else if(url.startsWith('/api/projects?run=')){
       posts++
       data=saved={...JSON.parse(opts.body),id:1,title:'Đồi chè',status:'draft',revision:'abc'}
     }else if(url==='/api/projects/1/run?sid=0'){
       assert.equal(JSON.parse(opts.body).revision,'abc')
       posts++
       data=saved={...saved,status:'review'}
     }else if(url==='/api/projects/1')data=saved
     else throw Error(url)
     return Response.json(data)
   }
   w.eval(scripts.join(';\n'))
 }
 const el=selector=>{const e=d.querySelector(selector);assert(e,selector);return e}
 const button=label=>{const b=[...d.querySelectorAll('button')].find(x=>x.textContent.trim().includes(label));assert(b,label);return b}
 async function click(label){button(label).click();await delay(30)}
 async function input(selector,value){
   const field=el(selector)
   field.value=value
   field.dispatchEvent(new w.Event(field.tagName==='SELECT'?'change':'input',{bubbles:true}))
   await delay(10)
 }
 try{
   mount()
   await delay(20)
   await click('Tìm ý tưởng')
   assert.equal(d.querySelectorAll('.ideas h3').length,3)
   await click('Dùng ý tưởng')
   await click('Hoạt hình 3D')
   await input('.story','Milo trên đồi chè')
   w.dispatchEvent(new w.Event('pagehide'))
   const cache=w.sessionStorage.getItem('studio.edit.v1')
   assert.equal(JSON.parse(cache).premise,'Milo trên đồi chè')
   w.close()
   mount(cache)
   await delay(10)
   assert.equal(el('.story').value,'Milo trên đồi chè')
   assert.equal(button('Hoạt hình 3D').getAttribute('aria-pressed'),'true')
   await click('Chia cảnh')
   assert.equal(d.querySelectorAll('.shot').length,36)
   el('[aria-label="Xóa cảnh"]').click()
   await delay(5)
   assert.equal(d.querySelectorAll('.shot').length,35)
   await click('Hoàn tác')
   assert.equal(d.querySelectorAll('.shot').length,36)
   await click('Xem lại')
   assert(el('dialog').open)
   assert.equal(posts,0)
   await click('Quay lại')
   assert.equal(posts,0)
   await click('Xem lại')
   el('dialog .primary').click()
   await delay(40)
   assert.equal(posts,1)
   assert.equal(w.sessionStorage.getItem('studio.edit.v1'),null)
   assert.equal(d.querySelectorAll('article section').length,12)
   await click('▶ Tạo video')
   assert(el('dialog').open)
   assert.equal(posts,1)
   el('dialog .primary').click()
   await delay(40)
   assert.equal(posts,2)
   await click('Sau →')
   assert(d.body.textContent.includes('Trang 2 / 3'))
   await click('cảnh cần xử lý')
   assert.equal(d.querySelectorAll('article section').length,1)
   assert(d.body.textContent.includes('CẢNH 24'))
   await click('Tổng quan')
   await input('[aria-label="Tìm dự án"]','doi che')
   assert.equal(el('.library .link').textContent,'Đồi chè')
   await click('Kịch bản')
   await input('.story','Chỉnh lại')
   conflict=true
   w.dispatchEvent(new w.KeyboardEvent('keydown',{ctrlKey:true,key:'s'}))
   await delay(30)
   assert(button('Lưu thành bản sao'))
   assert.equal(posts,2)
   console.log('DOM OK: ideas, edit, reload, restore, split, undo, confirmation, paging, filters, stale save')
 }finally{w?.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})
