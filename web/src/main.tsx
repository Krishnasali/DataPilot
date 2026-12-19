import {useState, useEffect, useRef} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

type Config = {
  name: string, title: string, description: string, action: string, query: string,
  modes: string[], accept: string, prompt: string, max_files?: number, questions?: string[]
}
type Report = {
  metrics: Record<string,string|number>, columns: string[], rows: (number|string)[][],
  summary: string, chart: [string,number][], heading: string,
  detail?: string, image?: string, note?: string
}

async function api(url:string, options?: RequestInit) {
  const res=await fetch('/api/'+url,options)
  const body=await res.json()
  if(!res.ok) throw Error(typeof body.detail==='string'?body.detail:'Check your inputs and try again.')
  return body
}

function Chart({data}:{data:Report['chart']}) {
  const [point, focus]=useState(0)
  if(!data.length) return null
  const index=Math.min(point,data.length-1)
  const vals=data.map(d=>d[1]), max=Math.max(...vals,0), min=Math.min(...vals,0)
  const y=(v:number)=>174-156*(v-min)/(max-min||1)
  const w=700/data.length
  return <div className="plot">
    <div className="line"><span>{data[index][0]}</span><strong>{data[index][1].toLocaleString()}</strong></div>
    <svg viewBox="0 0 700 188" role="img" aria-label="Chart of results">
      {[18,57,96,135,174].map(a=><path key={a} d={'M0 '+a+' H700'} stroke="var(--line)"/>)}
      {data.map(([label,value],i)=><g key={i} onPointerEnter={()=>focus(i)} onClick={()=>focus(i)}
        tabIndex={0} onFocus={()=>focus(i)} aria-label={label+' '+value}>
        <rect x={w*i} y="0" height="188" width={w} fill="transparent"/>
        <rect x={w*(i+.12)} width={w*.76} rx={Math.min(6,w*.15)} y={Math.min(y(0),y(value))}
          height={Math.max(1,Math.abs(y(value)-y(0)))} fill="var(--accent)" opacity={index===i?1:.48}/>
      </g>)}
    </svg>
    <div className="line muted"><span>{data[0][0]}</span><span>{data.at(-1)?.[0]}</span></div>
  </div>
}

function Workspace({config:c}:{config:Config}) {
  const [mode,select]=useState(c.modes[0])
  const [query,edit]=useState(c.query)
  const [data,show]=useState<Report>()
  const [busy,setBusy]=useState(true)
  const [error,warn]=useState('')
  const [history,log]=useState<string[][]>([])
  const [dark,theme]=useState(localStorage.getItem('theme')==='night')
  const [source,setSource]=useState('Demo')
  const [filter,search]=useState('')
  const [thread,remember]=useState<string[]>([])
  const input=useRef<HTMLInputElement>(null)
  async function run(demo=false){
    setBusy(true)
    warn('')
    try {
      const form=new FormData()
      form.set('mode',mode)
      form.set('query',query)
      const files=Array.from(input.current?.files||[])
      files.forEach(file=>form.append('files',file))
      const result:Report=await api(demo?'demo':'analyze',demo?{}:{method:'POST',body:form})
      if(demo){
        edit(c.query)
        select(c.modes[0])
        if(input.current) input.current.value=''
        remember([])
      }else if(c.name==='DocuMind'){
        remember(h=>[query+' — '+result.summary,...h].slice(0,8))
      }
      show(result)
      setSource(demo?'Sample':files.length?files.map(f=>f.name).join(', '):'Session')
      search('')
      log(await api('history'))
    }catch(e){warn(String(e))}
    finally{setBusy(false)}
  }
  useEffect(()=>{void run(true)},[])
  function download(){
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    a.download=c.name+'-report.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),2000)
  }
  function dictate(){
    const speech=window as any
    const Voice=speech.SpeechRecognition||speech.webkitSpeechRecognition
    if(!Voice) return warn('Speech recognition is unavailable here. Type your answer instead.')
    const recognition=new Voice()
    recognition.lang='en-IN'
    recognition.onresult=(e:any)=>edit(q=>q+' '+e.results[0][0].transcript)
    recognition.onerror=()=>warn('Dictation stopped. Check microphone access.')
    recognition.start()
  }
  return <div className={dark?'app dark':'app'}>
    <header><nav><b><svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="9" fill="var(--accent)"/>
      <path d="M7 22 L14 8 L18 16 L25 10 M13 24 L20 21 L25 24" stroke="white" strokeWidth="2.6" fill="none"/>
    </svg>{c.name}</b>
    <div className="actions"><a href="/docs">API docs ↗</a>
      <button onClick={()=>{localStorage.setItem('theme',dark?'day':'night');theme(!dark)}}>{dark?'Light':'Dark'} mode</button>
    </div></nav></header>
    <main>
      <div className="intro line"><div><small>Analysis workspace</small><h1>{c.title}</h1><p>{c.description}</p></div>
      <div className="actions"><button onClick={download} disabled={!data}>↓ JSON</button>
      <button onClick={()=>window.print()} disabled={!data}>Print / PDF</button></div></div>
      {error&&<p className="error" role="alert">{error} {data?'Showing the previous report.':''}</p>}
      <div className="layout">
      <aside><section><h2>Inputs</h2>
        <fieldset disabled={busy}>
        {c.accept&&<label>Source files<input ref={input} type="file" accept={c.accept} multiple={(c.max_files||1)>1}/>
        <span className="muted">{c.accept} · 16 MiB total</span></label>}
        <label>Mode<select value={mode} onChange={e=>select(e.target.value)}>{c.modes.map(m=><option key={m}>{m}</option>)}</select></label>
        {c.questions&&<p>{c.questions[c.modes.indexOf(mode)]}</p>}
        {c.prompt&&<label>{c.prompt}<textarea rows={c.name==='CodeSense'||c.questions?9:4} value={query} onChange={e=>edit(e.target.value)}/></label>}
        {c.questions&&<><button onClick={dictate}>Dictate answer</button><p>Browser dictation may send audio to your speech provider.</p></>}
        <button id="run" className="primary" onClick={()=>run()}>{busy?'Working…':c.action+' →'}</button>
        <button id="demo" onClick={()=>run(true)}>Reset to sample</button>
        </fieldset>
      </section>
      {thread.length>0&&<section><h2>Session questions</h2>{thread.map((q,i)=><p key={i}>{q}</p>)}</section>}
      {history.length>0&&<section><h2>Recent runs</h2>{history.slice(0,5).map(([d,m])=><p className="line" key={d}>{m}<span>{new Date(d).toLocaleTimeString()}</span></p>)}</section>}
      </aside>
      {data&&<article aria-live="polite">
      <div className="cards">{Object.entries(data.metrics).map(([key,v])=><section key={key}><small>{key}</small><b>{v}</b></section>)}</div>
      <section><div className="line"><h2>{data.heading}</h2><span className="tag">{source}</span></div>
      <p className="summary">{data.summary}</p>
      {data.image&&<img alt="Diagnostic visualization" src={data.image}/>}
      <Chart data={data.chart}/>{data.detail&&<pre>{data.detail}</pre>}
      {data.note&&<p>{data.note}</p>}</section>
      <section><div className="line"><h2>Results · {data.rows.length}</h2>
        <input type="search" placeholder="Filter rows" aria-label="Filter rows" value={filter} onChange={e=>search(e.target.value)}/></div>
      <div className="scroll"><table><thead><tr>{data.columns.map(col=><th key={col}>{col}</th>)}</tr></thead>
      <tbody>{data.rows.filter(r=>r.join(' ').toLowerCase().includes(filter.toLowerCase())).map((row,i)=>
        <tr key={i}>{row.map((cell,j)=><td key={j}>{cell}</td>)}</tr>)}</tbody></table></div></section>
      </article>}
      </div>
    </main>
  </div>
}

const root=createRoot(document.getElementById('root')!)
api('config').then(config=>root.render(<Workspace config={config}/>)).catch(e=>root.render(<p>{String(e)}</p>))
