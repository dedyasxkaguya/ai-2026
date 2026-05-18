from groq import Groq
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import os
import pandas as pd

load_dotenv()

client = Groq(
    api_key=os.getenv('GROQ_API_KEY')
)

SCHEMA = '''
Table: students

Columns:
- student_id (VARCHAR)
- gender (VARCHAR)
- age (INT)
- study_hours (FLOAT)
- attendance_pct (FLOAT)
- sleep_hours (FLOAT)
- final_score (FLOAT)
- passed (INT: 1=lulus, 0=tidak lulus)
'''


def nl_to_sql(pertanyaan: str) -> str:

    prompt = f'''
You are a MySQL Expert.

Database Schema:
{SCHEMA}

Rules:
1. Only output SQL query
2. No markdown
3. No explanation
4. Use LIMIT 10 for display queries without specific amount
5. Use COUNT(*) for total/jumlah questions
6. Use proper MySQL syntax
7. Understand Indonesian and English questions
8. If the question(s) is unrellevant with database, just give the person a random student from STU0001 TO STU0500

Examples:

Q: tampilkan siswa yang lulus
SQL:
SELECT * FROM students WHERE passed = 1 LIMIT 10;

Q: jumlah siswa perempuan
SQL:
SELECT COUNT(*) FROM students WHERE gender = 'Female';

Q: rata-rata nilai siswa laki-laki
SQL:
SELECT AVG(final_score) FROM students WHERE gender = 'Male';

Q: siswa dengan nilai tertinggi
SQL:
SELECT * FROM students ORDER BY final_score DESC LIMIT 1;

User Question:
{pertanyaan}

SQL:
'''

    response = client.chat.completions.create(
        model='llama-3.1-8b-instant',
        messages=[
            {
                'role': 'user',
                'content': prompt
            }
        ],
        temperature=0.1,
        max_tokens=150
    )

    sql = response.choices[0].message.content.strip()

    sql = sql.replace('```sql', '')
    sql = sql.replace('```', '')
    sql = sql.replace('SQL:', '')
    sql = sql.strip()

    return sql


def execute_query(sql: str) -> dict:
    try:

        engine = create_engine(
            f'mysql+pymysql://{os.getenv("DB_USER")}:'
            f'{os.getenv("DB_PASSWORD")}'
            f'@{os.getenv("DB_HOST")}/'
            f'{os.getenv("DB_NAME")}'
        )
        with engine.connect() as conn:

            result = pd.read_sql(
                sql,
                con=conn.connection
            )
            return {
                'status': 'success',
                'data': result.to_dict(orient='records'),
                'total': len(result)
            }

    except Exception as e:

        return {
            'status': 'error',
            'message': str(e)
        }


def generate_natural_answer(
    pertanyaan: str,
    data
) -> str:

    prompt = f'''
You are an AI Data Analyst.

User question:
{pertanyaan}

SQL Result:
{data}

Database Schema:
{SCHEMA}

Task:
- Answer naturally like ChatGPT
- Use Indonesian
- Make response short, clear, friendly
- Explain the result from the data
- Do not mention SQL
- Do not output JSON
- If the user question is unrelevant with the database (schema), return the message with :
    "Maaf, pertanyaan kamu tidak relevan dengam database"
'''

    response = client.chat.completions.create(
        model='llama-3.1-8b-instant',
        messages=[
            {
                'role': 'user',
                'content': prompt
            }
        ],
        temperature=0.3,
        max_tokens=200
    )

    jawaban = response.choices[0].message.content.strip()

    return jawaban

def generateTitle(data, pertanyaan):

    prompt = f'''
Sistem: Kamu adalah AI spesialis pembuat judul percakapan tingkat lanjut (Advanced Chat Titling). Tugasmu adalah menganalisis pertanyaan user DAN data yang diberikan, lalu menciptakan judul yang SANGAT SPESIFIK berdasarkan kombinasi keduanya.

CARA BERPIKIR (Lakukan dalam hati, jangan ditulis):
1. Baca pertanyaan user. Cari tahu: 
   - Apa tindakan utamanya? (menampilkan, membandingkan, mencari anomali, mengelompokkan)
   - Ada berapa banyak entitas yang diminta? (5 siswa, 3 siswa, semua data)
   - Apa batasan/filter uniknya? (usia, gender, jam belajar, kehadiran, nilai)
   - Ada berapa syarat yang digabung? (lulus TAPI kehadiran rendah, nilai tinggi TAPI tidur kurang)
2. Cek data yang diberikan: kolom apa saja yang relevan dengan pertanyaan?
3. Rumuskan judul yang menangkap semua unsur penting dari pertanyaan user.

ATURAN KETAT PEMBUATAN JUDUL:
1. JUDUL HARUS MENCERMINKAN PERTANYAAN USER, bukan sekadar mendeskripsikan data.
2. JANGAN PERNAH gunakan judul generik seperti: "Analisis Data Siswa", "Data Nilai", "Query Database", "Tanya Jawab".
3. Judul harus mengandung:
   - Angka/jumlah spesifik dari pertanyaan (jika user menyebut "5 siswa", tulis "5 Siswa"; jika "di bawah 4 jam", tulis "di Bawah 4 Jam")
   - Nama kolom/filter yang disebut user (jam belajar, kehadiran, usia, gender, nilai akhir, status lulus)
   - Kontras atau anomali jika ada (contoh: "Meski", "Padahal", "Tapi", "dengan", "Berdasarkan")
4. JANGAN menyalin mentah-mentah contoh. Gunakan kata-kata dari pertanyaan user asli.
5. Bahasa Indonesia natural, padat, maksimal 144 karakter, 1 kalimat/frasa.
6. JANGAN gunakan kata "SQL", "Database", "JSON", "Judul:", "Ini judulnya:". Langsung judulnya saja.

CONTOH TRANSFORMASI (Inspirasi pola, JANGAN disalin):
- Pertanyaan: "Tampilkan 5 siswa perempuan yang lulus dengan nilai tertinggi, tapi waktu belajar mereka kurang dari 4 jam sehari dan sering begadang."
  → Judul: 5 Siswa Perempuan Lulus Nilai Tertinggi dengan Jam Belajar di Bawah 4 Jam

- Pertanyaan: "Cari siswa yang memiliki jam belajar paling lama di atas 12 jam, tetapi hasil akhirnya dinyatakan tidak lulus."
  → Judul: Siswa Tidak Lulus Meski Jam Belajar Ekstrem di Atas 12 Jam

- Pertanyaan: "Bandingkan rata-rata nilai akhir antara siswa laki-laki dan perempuan yang memiliki waktu tidur ideal minimal 8 jam."
  → Judul: Perbandingan Nilai Akhir Siswa Berdasarkan Gender dengan Waktu Tidur Minimal 8 Jam

Data yang diberikan:
{data}

Pertanyaan user:
{pertanyaan}

Berikan judul yang spesifik sekarang (langsung judulnya saja):
    '''


    response = client.chat.completions.create(
        model='llama-3.1-8b-instant',
        messages=[
            {
                'role': 'user',
                'content': prompt
            }
        ],
        temperature=0.3,
        max_tokens=256
    )

    jawaban = response.choices[0].message.content.strip()

    return jawaban