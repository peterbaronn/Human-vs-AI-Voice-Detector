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

def reset():
    st.session_state.counter += 1
    st.session_state.pop("result", None)

st.session_state.setdefault("counter", 0)
key = str(st.session_state.counter)
with st.container(border=True):
    source = st.radio("Sumber audio", ["Unggah file", "Rekam suara"], horizontal=True,
                      on_change=reset, label_visibility="collapsed")
    if source == "Unggah file":
        audio = st.file_uploader("Pilih file audio", type=["wav","mp3","m4a","ogg","flac","webm"],
                                 key="upload"+key, label_visibility="collapsed")
    else:
        audio = st.audio_input("Rekam satu kalimat", key="mic"+key)
    st.caption("Untuk hasil lebih baik, gunakan satu kalimat yang jelas selama 3–10 detik.")
    if audio is not None:
        content = audio.getvalue()
        suffix = Path(audio.name).suffix.lower() if source == "Unggah file" else ".wav"
        token = (source, hashlib.sha256(content).hexdigest())
        if source == "Unggah file":
            st.markdown("**Dengarkan kembali**")
            mime = {".mp3":"mpeg",".m4a":"mp4"}.get(suffix, suffix.lstrip("."))
            st.audio(content, format="audio/"+mime)
    else:
        st.session_state.pop("result", None)
    left,right = st.columns([2,1])
    submit = left.button("Analisis suara", type="primary", disabled=audio is None, use_container_width=True)
    right.button("Ulangi", on_click=reset, disabled=audio is None, use_container_width=True)

if submit and audio is not None:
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
if audio is not None and saved and saved[0] == token:
    r = saved[1]
    ai = r["label"] == "AI"
    label = "Suara sintetis (AI)" if ai else "Suara manusia"
    st.markdown(f"""<div class="verdict {'tts' if ai else ''}"><small>HASIL PREDIKSI</small>
    <strong>{label}</strong>Skor AI {r['p_ai']:.1%} &nbsp; · &nbsp; Durasi {r['duration_sec']:.1f} detik</div>""", unsafe_allow_html=True)
    st.progress(float(r["p_ai"]))
    st.caption(f"Model memilih AI jika skor mencapai {r['threshold']:.1%}. Hasil ini merupakan perkiraan.")
    with st.expander("Detail analisis"):
        st.write(f"Jumlah potongan audio yang dianalisis  ·  {len(r['window_p_ai'])}")
        st.write("Hening digital terdeteksi dan diisi derau ruangan." if r["digital_silence"] else "Tidak ada hening digital yang perlu diisi.")
        if len(r["window_p_ai"]) > 1:
            st.bar_chart({"Mulai (detik)": r["window_starts_sec"],"Skor AI": r["window_p_ai"]},
                         x="Mulai (detik)", y="Skor AI")

with st.expander("Tentang model"):
    st.markdown(f"""**Cakupan Model**

- Bahasa Indonesia, dengan rekaman manusia dari 10 pembicara dan suara sintetis Microsoft Edge TTS.
- XLS-R V3 menggunakan layer {', '.join(map(str,cfg['layers']))} dan ambang {cfg['threshold']:.3f}.
- Pada pengujian proyek, 999 dari 1.000 klip bersih diklasifikasikan dengan benar. Akurasi pada gema 0,5 detik sebesar 95,7%. Angka ini belum mencakup penyaringan ucapan.

Silero VAD memeriksa keberadaan ucapan sebelum klasifikasi. Rekaman yang terlalu pelan dapat terlewat. Model belum diuji pada kloning suara dan mesin TTS lain.""")
st.caption("IS794 Deep Learning  ·  Kelompok 1  ·  Universitas Multimedia Nusantara")
