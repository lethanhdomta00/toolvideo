const fs = require('node:fs')
const assert = require('node:assert')
const vue = require('../frontend/node_modules/vue')
const template = fs.readFileSync('frontend/index.html','utf8').split('<body>')[1].split('</body>')[0]
const app = fs.readFileSync('frontend/app.js','utf8').replace("}).mount('#studio')","})")
let options
new Function('Vue',fs.readFileSync('frontend/creative.js','utf8')+'\n'+app)({createApp:x=>options=x})
const render=vue.compile(template)
async function check(){
  for(let tab=0;tab<6;tab++){
    const instance=vue.createSSRApp({...options,render,data(){
      const state=options.data()
      state.tab=tab
      if(tab===5)state.guide={intro:'<h1>Hướng dẫn sử dụng</h1>',chapters:[{id:'loi',title:'Sửa lỗi',html:'<p>Ví dụ</p>'}]}
      state.p.id=1
      state.p.status='queued'
      state.p.voice.mode='local'
      state.showIdeas=true
      state.ideas=[{title:'Chuyến đi',lines:['Xa nhà']}]
      state.p.scenes=[]
      state.state.accounts=[{status:'ready',label:'Test'}]
      state.p.characters=[{name:'An',refs:[]}]
      state.p.scenes=[{title:'Test',characters:['An'],duration:5,status:'pending'}]
      return state
    }})
    const html=await require('../frontend/node_modules/vue/server-renderer').renderToString(instance)
    assert(html.includes('<article>'))
    if(tab===5)for(const label of ['Hướng dẫn sử dụng','Mục lục','guide-loi','<p>Ví dụ</p>'])assert(html.includes(label))
    assert(!html.includes('{{'))
    if(tab===1) for(const label of ['Chuyến đi','Hoạt hình 3D','Nghe thử','Lời đọc cảnh 1']) assert(html.includes(label))
  }
  console.log('Vue: 6 views passed')
}
check().catch(e=>{console.error(e);process.exitCode=1})

const vm=options.data()
Object.assign(vm,options.methods)
for (const [key,get] of Object.entries(options.computed)) Object.defineProperty(vm,key,{get})
assert.equal(vm.plannedCount,36)
vm.p.target_seconds=600
assert.equal(vm.plannedCount,120)
vm.p.target_seconds=17
for(let i=0;i<4;i++)vm.add()
assert.equal(vm.total,17)
assert.equal(vm.mismatch,false)
vm.p.target_seconds=180
assert.equal(vm.mismatch,true)
vm.p.target_seconds=null
assert.equal(vm.total,20)
vm.genre='Phiêu lưu'
vm.subject='Một chú chó nhỏ'
vm.suggest()
assert.equal(new Set(vm.ideas.map(i=>i.title)).size,3)
assert(vm.ideas.every(i=>i.lines[0].startsWith(vm.subject)))
vm.p.scenes=[]
vm.useIdea(vm.ideas[0])
assert.equal(vm.p.premise.split('\n').length,3)
vm.applyStyle('Hoạt hình 3D')
assert(vm.p.style.visual.includes('3D'))
vm.p.voice.mode='local'
assert(!('dialogue' in vm.sceneFields))
