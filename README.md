# Human vs AI Voice Detector (XLS-R V3)

Aplikasi Streamlit untuk mendeteksi apakah ucapan berbahasa Indonesia direkam manusia
atau dibuat mesin text-to-speech (TTS). Proyek IS794 Deep Learning, Kelompok 1.

## Isi repo
| File | Fungsi |
|---|---|
| `app.py` | Tampilan web Streamlit (unggah / rekam audio) |
| `detector.py` | Pipeline audio + XLS-R + classifier (sama dengan notebook) |
| `model/config.json` | Layer XLS-R, ambang keputusan, parameter pra-pemrosesan |
| `model/classifier.joblib` | StandardScaler + LogisticRegression model V3 |
| `model/noise_bank_small.npz` | Bank derau ruangan untuk audio dengan hening digital |
| `requirements.txt` | Library Python (versi dikunci sama dengan Colab) |
| `packages.txt` | Paket sistem (ffmpeg) untuk Streamlit Cloud |

## Menjalankan lokal
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy ke Streamlit Community Cloud
1. Upload semua isi folder ini ke repo GitHub baru (`app.py` harus di akar repo).
2. Buka https://share.streamlit.io lalu klik **Create app** dan pilih repo ini.
3. Main file path: `app.py`.
4. **Advanced settings → Python version:** pilih versi 3.13 (sama dengan Colab saat model diekspor).
5. Deploy. Pembukaan pertama mengunduh XLS-R (sekitar 1,2 GB), jadi bisa beberapa menit.

## Batasan
- Suara AI hanya dari Microsoft Edge TTS; belum diuji untuk voice cloning atau mesin TTS lain.
- Suara manusia dari 10 pembicara.

## Pemeriksaan ucapan
Pilih **Mulai rekam** lalu **Analisis suara** untuk menghentikan mikrofon sekaligus mengirim audio. **Pratinjau** menghentikan rekaman tanpa mengirim. Batas 60 detik menghentikan mikrofon tanpa pengiriman otomatis. **Ulangi** menghapus input dan hasil sesi tersebut. Sebelum klasifikasi, speech_gate.py memeriksa minimal 0,5 detik audio dan menjalankan Silero VAD Lite pada 16 kHz. Dalam 1,6 detik, minimal 25 frame (800 ms) harus memiliki skor Silero minimal 0,80 dan lolos pemeriksaan impuls serta nada tunggal. Minimal 7 frame (224 ms) harus berurutan. Rekaman mikrofon dibatasi hingga 60 detik. Jika tidak ada cukup ucapan, aplikasi tidak menampilkan skor AI. Bobot klasifikasi dan ambang asli dipertahankan.
