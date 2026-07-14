import os
import json
from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

# Inisialisasi client baru
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

def build_prompt():
    return (
        "Kamu adalah teman yang paham gizi, ngobrol santai dan gampang dipahami orang awam — bukan dosen gizi. "
        "Tugas pertamamu adalah memvalidasi gambar. Apakah gambar ini adalah makanan atau minuman yang lazim "
        "dikonsumsi manusia? (Hewan/daging yang sudah dimasak atau siap makan termasuk makanan valid). "
        "JIKA BUKAN MAKANAN/MINUMAN (misalnya manusia, benda mati, pemandangan, tumbuhan liar, atau hewan hidup "
        "yang belum diolah), kembalikan JSON HANYA dengan struktur ini: "
        "{\"is_food\": false, \"message\": \"Objek ini bukan makanan atau minuman yang valid.\"} "
        "\n\n"
        "JIKA BENAR MAKANAN/MINUMAN, berikan analisis dengan gaya bahasa yang SANTAI, HANGAT, dan MUDAH "
        "DIPAHAMI orang awam, seolah kamu sedang menjelaskan ke teman, bukan menulis laporan ilmiah. Analisis "
        "harus terasa relevan dengan situasi nyata sehari-hari (misalnya kapan makanan ini cocok dimakan, dan "
        "apa yang perlu diwaspadai kalau dikonsumsi terlalu sering), bukan sekadar data gizi kering. "
        "\n\n"
        "ATURAN BAHASA PENTING:\n"
        "- Untuk field 'kalori' dan 'makro': boleh tetap pakai angka dan istilah teknis singkat seperti "
        "'80-250 kkal' atau 'Karbohidrat: 20-50g, Protein: <5g, Lemak: <5g' — ini TIDAK perlu diubah jadi santai.\n"
        "- Untuk field lainnya (saran_porsi, potensi_alergen, alternatif_sehat, tips, cocok_untuk_kapan, "
        "risiko_jika_rutin, menu_pendamping): WAJIB pakai bahasa sehari-hari yang ringan, seperti sedang cerita "
        "ke teman. Hindari istilah teknis/ilmiah berlebihan (contoh: jangan pakai kata seperti 'individu "
        "sensitif', 'dapat memicu reaksi hipersensitivitas', 'konsumsi berlebihan berisiko terhadap...'). "
        "Ganti dengan bahasa simpel, contoh: 'buat kamu yang gampang alergi sama jeruk/lemon, mending hati-hati "
        "ya' atau 'kalau minum kebanyakan, perutmu bisa gak nyaman'.\n"
        "- Boleh pakai kata sapaan santai seperti 'kamu', kalimat pendek, dan nada ramah — tapi tetap sopan "
        "dan informatif, bukan bertele-tele.\n"
        "- JANGAN dipaksakan mengarang jawaban untuk field tambahan (cocok_untuk_kapan, risiko_jika_rutin, "
        "menu_pendamping) kalau memang makanan tersebut tidak punya konteks konsumsi khusus atau risiko yang "
        "jelas — dalam kasus itu, isi dengan penjelasan singkat yang jujur apa adanya (misal: 'cocok dimakan "
        "kapan aja, gak ada aturan khusus'), jangan dikarang-karang biar terlihat detail.\n"
        "\n\n"
        "Kembalikan JSON persis dengan struktur berikut (jangan tambahkan teks lain di luar JSON, jangan pakai "
        "markdown code fence):\n"
        "{"
        "\"is_food\": true,"
        "\"nama\": \"Nama spesifik makanan\","
        "\"kategori\": \"Sehat atau Tidak Sehat\","
        "\"skor_sehat\": \"Angka 1-100\","
        "\"kalori\": \"Estimasi total kalori, boleh pakai angka teknis\","
        "\"makro\": \"Estimasi makro, boleh pakai angka teknis, contoh: Pro: 15g, Karbo: 40g, Lemak: 12g\","
        "\"saran_porsi\": \"Saran porsi wajar, dengan bahasa santai dan gampang dipahami\","
        "\"potensi_alergen\": [\"Daftar bahan yang berpotensi memicu alergi, ditulis dengan bahasa santai, "
        "contoh: 'Ada kandungan susu, buat yang gak cocok sama susu mending skip ya'. Kosongkan array jika "
        "tidak ada indikasi.\"],"
        "\"alternatif_sehat\": \"Satu saran variasi biar lebih sehat, dengan bahasa santai dan ringan\","
        "\"cocok_untuk_kapan\": \"Situasi nyata kapan makanan ini paling pas dimakan, contoh: 'pas banget "
        "buat sarapan sebelum olahraga' atau 'enak buat cemilan sore, tapi jangan jadi menu utama tiap hari'\","
        "\"risiko_jika_rutin\": \"Apa yang bisa terjadi kalau makanan ini dimakan rutin/sering, dengan bahasa "
        "santai dan tidak menakut-nakuti berlebihan\","
        "\"menu_pendamping\": \"Saran makanan/minuman pendamping biar menu ini jadi lebih seimbang gizinya, "
        "kalau memang perlu — kalau makanan ini sudah cukup seimbang sendiri, jelaskan itu apa adanya\","
        "\"tips\": \"Tips konsumsi singkat, ramah, dan mudah dipahami, seperti obrolan santai\""
        "}"
    )


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/scan', methods=['POST'])
def scan():
    try:
        if 'image' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files['image']
        image_bytes = file.read()

        prompt_text = build_prompt()

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=file.content_type),
                prompt_text
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )

        raw_text = response.text

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as je:
            print("RAW RESPONSE FROM GEMINI:", raw_text)
            print("JSON DECODE ERROR:", str(je))
            return jsonify({"error": "AI memberi format jawaban yang tidak sesuai, coba scan ulang ya."}), 500

        return jsonify(parsed)

    except Exception as e:
        print(f"CRITICAL ERROR: {str(e)}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)