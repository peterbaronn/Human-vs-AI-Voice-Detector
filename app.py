"""Human vs AI Voice Detector • Streamlit"""
import hashlib
import json
import tempfile
from pathlib import Path

import streamlit as st

from detector import Detector, decode_audio
from speech_gate import NoSpeech, check_speech

st.set_page_config(page_title="Human vs AI · Deteksi Suara", page_icon="🎙️", layout="centered")
MODEL = Path(__file__).parent / "model"
cfg = json.loads((MODEL / "config.json").read_text())


@st.cache_resource(show_spinner="Menyiapkan model XLS-R. Pemuatan pertama bisa memakan waktu beberapa menit.")
def load_detector():
    return Detector(model_dir=MODEL)


def analyze(content, suffix):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / ("audio" + suffix)
        path.write_bytes(content)
        y = decode_audio(str(path), cfg["sr"])
    check_speech(y, cfg["sr"])
    seed = int(hashlib.md5(content).hexdigest()[:8], 16)
    return load_detector().classify_speech(y, seed)


st.markdown("""
<style>
.block-container {max-width: 800px; padding-top: 3.7rem; padding-bottom: 2rem;}
.hero {position:relative;overflow:hidden;background:radial-gradient(ellipse at 97% 90%,#584ccc,transparent 62%),linear-gradient(115deg,#141939,#292660);
border-radius:24px;padding:clamp(22px,5vw,38px);color:white;margin-bottom:8px;}
.hero .tag {color:#81e9dc;font-size:11px;letter-spacing:2px;font-weight:700;}
.hero h1 {color:white;font-size:clamp(29px,5vw,42px);letter-spacing:-1.3px;line-height:1.1;padding:18px 0 10px;}
.hero p {position:relative;color:#e1e4ff;font-size:15px;max-width:64%;line-height:1.55;margin:0;}
.wave {position:absolute;right:4%;width:30%;top:13%;height:74%;display:flex;align-items:center;justify-content:space-evenly;}
.wave i {width:2%;border-radius:10px;background:linear-gradient(#adfff0,#81e6e5,#998cf9);}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:20px;}
div[data-testid="stButton"] button {min-height:46px;border-radius:12px;font-weight:600;}
.verdict {padding:20px 22px;background:#def7ee;color:#125843;border-radius:16px;margin-bottom:8px;}
.verdict.tts {background:#edeaff;color:#443394;}
.verdict small {font-size:11px;letter-spacing:1.6px;font-weight:700;}
.verdict strong {font-size:26px;display:block;margin:4px 0;}
@media(max-width:580px){.hero p{max-width:100%;font-size:14px}.wave{width:22%;height:25%;top:4%}.hero .tag{letter-spacing:1px}}
</style>
""", unsafe_allow_html=True)
heights = [5,11,8,20,31,14,8,22,49,30,18,36,67,86,56,32,20,44,65,29,18,39,47,23,14,27,19,8,13,6]
bars = "".join(f'<i style="height:{h}%"></i>' for h in heights)
st.markdown(f"""<div class="hero"><div class="wave" aria-hidden="true">{bars}</div>
<div class="tag">VOICE DETECTOR &nbsp; / &nbsp; XLS-R V3</div>
<h1>Manusia atau AI?</h1>
<p>Periksa apakah ucapan bahasa Indonesia terdengar seperti suara manusia atau suara sintetis.</p></div>""", unsafe_allow_html=True)

import base64

recorder = st.components.v2.component("voice_capture_v3", html="""
<div class="studio">
<div class="status"><span class="dot"></span><span id="state" role="status">Mikrofon siap</span><time>00:00</time></div>
<canvas height="120" width="1100" aria-hidden="true"></canvas>
<audio controls hidden></audio>
<div class="actions"><button id="start">Mulai rekam</button><button id="pause" hidden>Pratinjau</button><button id="go" hidden>Analisis suara</button><button id="cancel" hidden>Ulangi</button></div>
<div id="hint">Ucapkan satu kalimat selama 3–10 detik. Hindari bunyi notifikasi.</div>
</div>
""",css="""
.studio{font:500 15px system-ui;color:#303059;padding:6px 0}
.status,.actions{display:flex;align-items:center;gap:9px}
.status{font-size:14px}.dot{width:9px;height:9px;border-radius:100%;background:#17a489}
.live .dot{background:#e64765;box-shadow:0 0 0 5px #ffdae5}
time{margin-left:auto;font:600 17px monospace}
canvas{width:100%;height:76px;display:block;background:#efeffd;border-radius:14px;margin:16px 0}
audio{width:100%;margin-bottom:12px}
button{cursor:pointer;padding:13px 8px;font:600 15px system-ui;flex:1;border:1px solid #d7daef;background:white;color:#363459;border-radius:12px}
button:hover{filter:brightness(.95)}button:disabled{opacity:.6;cursor:wait}
#start,#go{background:#5145cd;color:white;border-color:#5145cd;flex:2}
#go{order:-1}#hint{font-size:13px;line-height:1.5;color:#666886;margin-top:11px}
@media(max-width:480px){.actions{flex-wrap:wrap}#go{flex-basis:100%}button{font-size:14px}}
""",js=r"""
export default function({parentElement:p,setTriggerValue}){
 const q=s=>p.querySelector(s), root=q('.studio'), state=q('#state'), hint=q('#hint'),
 start=q('#start'), go=q('#go'), pause=q('#pause'), cancel=q('#cancel'),
 player=q('audio'), time=q('time'), canvas=q('canvas'), ctx=canvas.getContext('2d');
 let stream,rec,ac,analyser,raf,deadline,started,blob,url,dead=false,parts=[],busy=false;
 function release(){
   clearTimeout(deadline);cancelAnimationFrame(raf);
   if(stream)stream.getTracks().forEach(t=>t.stop());
   stream=null;if(ac)ac.close().catch(()=>{});ac=null;analyser=null;
   root.classList.remove('live');
 }
 function clearAudio(){
   player.pause();player.removeAttribute('src');player.hidden=true;
   if(url)URL.revokeObjectURL(url);url=null;blob=null;parts=[];
 }
 function draw(){
   const bins=new Uint8Array(512);if(analyser)analyser.getByteTimeDomainData(bins);
   ctx.clearRect(0,0,1100,120);
   for(let i=0;i<100;i++){
     const h=analyser?Math.min(110,5+Math.abs(bins[i*5]-128)*4):5+Math.sin(i*.24)**2*9;
     ctx.fillStyle=analyser?'#6453db':'#b1abe9';ctx.fillRect(i*11+3,60-h/2,5,h);
   }
   if(stream){time.textContent=new Date(performance.now()-started).toISOString().slice(14,19);raf=requestAnimationFrame(draw)}
 }
 function reset(){
   if(rec){rec.onstop=null;if(rec.state!=='inactive')rec.stop()}rec=null;
   release();clearAudio();busy=false;start.hidden=false;start.disabled=false;
   go.hidden=pause.hidden=cancel.hidden=true;go.disabled=false;
   state.textContent='Mikrofon siap';time.textContent='00:00';
   hint.textContent='Ucapkan satu kalimat selama 3–10 detik. Hindari bunyi notifikasi.';draw();
 }
 function send(){
   if(!blob||!blob.size){reset();state.textContent='Audio kosong. Silakan coba lagi.';return}
   player.pause();busy=true;go.disabled=true;cancel.hidden=true;pause.hidden=true;
   state.textContent='Mikrofon mati · mengirim rekaman';hint.textContent='Tunggu hasil analisis di bawah.';
   const reader=new FileReader();
   reader.onload=()=>{if(!dead)setTriggerValue('clip',reader.result)};
   reader.onerror=()=>{reset();state.textContent='Gagal membaca rekaman.'};
   reader.readAsDataURL(blob);
 }
 function stop(submit){
   if(busy)return;
   if(blob){if(submit)send();return}
   if(!rec||rec.state!=='recording')return;
   busy=true;go.disabled=true;pause.hidden=true;
   rec.onstop=()=>{
     if(dead)return;
     blob=new Blob(parts,{type:rec.mimeType||'audio/webm'});busy=false;go.disabled=false;
     if(submit){send();return}
     url=URL.createObjectURL(blob);player.src=url;player.hidden=false;
     state.textContent='Rekaman siap';hint.textContent='Dengarkan ulang atau pilih Analisis suara.';
   };
   rec.stop();release();
 }
 start.onclick=async()=>{
   start.disabled=true;state.textContent='Menghubungkan mikrofon…';
   try{
     const input=await navigator.mediaDevices.getUserMedia({audio:true});
     if(dead){input.getTracks().forEach(t=>t.stop());return}
     stream=input;rec=new MediaRecorder(stream);
     rec.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
     rec.onerror=()=>{reset();state.textContent='Rekaman gagal. Coba lagi.'};
     try{ac=new AudioContext();analyser=ac.createAnalyser();analyser.fftSize=512;
         ac.createMediaStreamSource(stream).connect(analyser)}catch(e){analyser=null}
     rec.start();started=performance.now();root.classList.add('live');
     state.textContent='Sedang merekam';start.hidden=true;pause.hidden=cancel.hidden=go.hidden=false;
     hint.textContent='Analisis suara langsung menghentikan rekaman. Untuk mendengarkan dulu, pilih Pratinjau.';
     deadline=setTimeout(()=>stop(false),60000);draw();
   }catch(e){reset();state.textContent='Mikrofon tidak tersedia';hint.textContent='Izinkan akses mikrofon di browser atau pilih Unggah file.'}
 };
 go.onclick=()=>stop(true);pause.onclick=()=>stop(false);cancel.onclick=reset;draw();
 const cleanup=()=>{dead=true;reset();window.removeEventListener('pagehide',cleanup)};
 window.addEventListener('pagehide',cleanup);return cleanup;
}
""")

def reset():
    st.session_state.counter += 1
    st.session_state.pop("result", None)
    st.session_state.pop("recording", None)

st.session_state.setdefault("counter", 0)
key = str(st.session_state.counter)
content = None
submit = False
with st.container(border=True):
    source = st.radio("Sumber audio", ["Rekam suara", "Unggah file"], horizontal=True,
                      on_change=reset, label_visibility="collapsed")
    if source == "Rekam suara":
        if "recording" not in st.session_state:
            event = recorder(key="studio"+key, on_clip_change=lambda: None)
            if event.clip:
                header, raw = event.clip.split(",",1)
                if len(raw) > 20_000_000:
                    st.error("Rekaman terlalu besar. Coba rekam lebih singkat.")
                    st.stop()
                st.session_state.recording = (base64.b64decode(raw, validate=True),
                                               ".mp4" if "mp4" in header else ".ogg" if "ogg" in header else ".webm")
                st.session_state.pending_analysis = True
                st.rerun()
        else:
            content, suffix = st.session_state.recording
            st.caption("Mikrofon mati · Rekaman terakhir")
            st.audio(content, format="audio/"+suffix[1:])
            submit = st.session_state.pop("pending_analysis", False)
            st.button("Rekam ulang",on_click=reset,use_container_width=True)
    else:
        audio = st.file_uploader("Pilih file audio", type=["wav","mp3","m4a","ogg","flac","webm"],
                                 key="upload"+key, label_visibility="collapsed")
        if audio is not None:
            content = audio.getvalue()
            suffix = Path(audio.name).suffix.lower()
            mime = {".mp3":"mpeg",".m4a":"mp4"}.get(suffix,suffix[1:])
            st.audio(content,format="audio/"+mime)
        left,right = st.columns([2,1])
        submit = left.button("Analisis suara", type="primary", disabled=content is None, use_container_width=True)
        right.button("Ulangi",on_click=reset,disabled=content is None,use_container_width=True)
if content is None:
    st.session_state.pop("result", None)
else:
    token=(source,hashlib.sha256(content).hexdigest())
if submit and content is not None:
    st.session_state.pop("result", None)
    try:
        with st.spinner("Memeriksa ucapan dan menganalisis suara…"):
            st.session_state.result = (token, analyze(content, suffix))
    except NoSpeech as e:
        st.warning(str(e))
    except Exception:
        import logging
        logging.exception("Analisis gagal")
        st.error("Analisis belum berhasil. Coba file WAV atau MP3 lain, lalu ulangi.")

saved = st.session_state.get("result")
if content is not None and saved and saved[0] == token:
    r = saved[1]
    ai = r["label"] == "AI"
    label = "Suara sintetis (AI)" if ai else "Suara manusia"
    st.markdown(f"""<div class="verdict {'tts' if ai else ''}"><small>HASIL PREDIKSI</small>
    <strong>{label}</strong>Skor AI {r['p_ai']:.1%} &nbsp; · &nbsp; Durasi {r['duration_sec']:.1f} detik</div>""", unsafe_allow_html=True)
    st.progress(float(r["p_ai"]))
    st.caption(f"Model memilih AI jika skor mencapai {r['threshold']:.1%}. Hasil ini merupakan perkiraan.")
    if len(r["window_p_ai"]) > 1:
        st.markdown("**Skor AI per potongan 3 detik**")
        for start, score in zip(r["window_starts_sec"],r["window_p_ai"]):
            st.progress(float(score), text=f"{start:.1f}–{start+3:.1f} dtk · {score:.1%}")
        st.caption("Waktu dihitung setelah pemangkasan hening di ujung audio. Skor akhir adalah rata-rata seluruh potongan.")
    st.caption("Model dilatih dengan Microsoft Edge TTS. Suara Google TTS dapat terbaca sebagai manusia.")
    with st.expander("Detail analisis"):
        st.write(f"Jumlah potongan audio yang dianalisis  ·  {len(r['window_p_ai'])}")
        st.write("Hening digital terdeteksi dan diisi derau ruangan." if r["digital_silence"] else "Tidak ada hening digital yang perlu diisi.")
with st.expander("Tentang model"):
    st.markdown(f"""**Cakupan Model**

- Bahasa Indonesia, dengan rekaman manusia dari 10 pembicara dan suara sintetis Microsoft Edge TTS.
- XLS-R V3 menggunakan layer {', '.join(map(str,cfg['layers']))} dan ambang {cfg['threshold']:.3f}.
- Pada pengujian proyek, 999 dari 1.000 klip bersih diklasifikasikan dengan benar. Akurasi pada gema 0,5 detik sebesar 95,7%. Angka ini belum mencakup penyaringan ucapan.

Silero VAD memeriksa sedikitnya 0,8 detik ucapan dalam rentang 1,6 detik. Bunyi impulsif dan nada tunggal disaring. Ucapan yang sangat pendek atau pelan dapat terlewat. Model belum diuji pada kloning suara dan mesin TTS lain.""")
st.caption("IS794 Deep Learning  ·  Kelompok 1  ·  Universitas Multimedia Nusantara")
