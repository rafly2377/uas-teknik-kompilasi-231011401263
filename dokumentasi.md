# Dokumentasi Tugas UAS — Simulasi Tahapan Kompilasi
## Konstruksi: Perulangan (While Loop)

---

## 1. Pemilihan Konstruksi

Konstruksi sintaksis yang dipilih untuk diimplementasikan adalah **perulangan `while`**.
Konstruksi ini dipilih karena mengandung elemen-elemen penting yang menarik untuk
disimulasikan pada setiap tahap kompilasi: ekspresi aritmatika, ekspresi relasional
(kondisi), deklarasi variabel bertipe, serta struktur kontrol alur (*control flow*)
berupa label dan lompatan (*goto*) pada tahap generasi kode.

---

## 2. Pattern (Pola Tata Bahasa / Grammar)

Grammar didefinisikan menggunakan pendekatan **Backus-Naur Form (BNF)** sederhana:

```
<program>    ::= <statement>*
<statement>  ::= <decl_stmt> | <assign_stmt> | <while_stmt>

<decl_stmt>  ::= "int" <id> ";"
                | "int" <id> "=" <expr> ";"

<assign_stmt>::= <id> "=" <expr> ";"

<while_stmt> ::= "while" "(" <condition> ")" "{" <statement>* "}"

<condition>  ::= <expr> <relop> <expr>

<expr>       ::= <term> (("+" | "-") <term>)*

<term>       ::= <id> | <number>

<relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="
```

**Contoh program input** yang memenuhi grammar di atas:

```c
int i = 0;
int sum = 0;
while (i < 10) {
    sum = sum + i;
    i = i + 1;
}
```

Program ini menjumlahkan angka 0 sampai 9 ke dalam variabel `sum`.

---

## 3. Implementasi Program

Program diimplementasikan dalam **Python 3** (file: `while_compiler.py`), dan dibagi
menjadi 4 modul/kelas utama yang merepresentasikan 4 tahap kompilasi.

### 3.1 Tahap 1 — Analisis Leksikal (`tokenize`)

* Menggunakan **regular expression** (`re`) dengan gabungan pola bernama (*named group*)
  untuk setiap jenis token: `NUMBER`, `INT`, `WHILE`, `ID`, `RELOP`, `ASSIGN`, `PLUS`,
  `MINUS`, `LPAREN`, `RPAREN`, `LBRACE`, `RBRACE`, `SEMI`.
* Fungsi `tokenize()` membaca source code karakter demi karakter menggunakan
  `re.finditer`, lalu mengklasifikasikan setiap potongan teks ke jenis token yang sesuai.
* Spasi/newline (`SKIP`) diabaikan, sedangkan karakter yang tidak dikenali akan
  memicu `LexicalError`.
* Output tahap ini adalah **daftar token**, misalnya:

  ```
  <INT:int> <ID:i> <ASSIGN:=> <NUMBER:0> <SEMI:;> ...
  <WHILE:while> <LPAREN:(> <ID:i> <RELOP:<> <NUMBER:10> <RPAREN:)> ...
  ```

### 3.2 Tahap 2 — Analisis Sintaksis (`Parser` → AST)

* Menggunakan teknik **recursive-descent parsing**, di mana setiap aturan grammar
  (`<statement>`, `<decl_stmt>`, `<while_stmt>`, `<expr>`, dst.) diimplementasikan
  sebagai satu method (`parse_statement`, `parse_decl`, `parse_while`, `parse_expr`, ...).
* Parser mengonsumsi token satu per satu menggunakan method `eat(type)`, yang akan
  melempar `SyntaxErrorCompiler` jika token yang ditemukan tidak sesuai urutan grammar.
* Hasil parsing berupa **Abstract Syntax Tree (AST)**, dibangun dari kelas-kelas node:
  `Program`, `DeclStmt`, `AssignStmt`, `WhileStmt`, `BinOp`, `Identifier`, `Number`.
* AST untuk contoh program di atas (disederhanakan):

  ```
  Program
    DeclStmt(int i) → init = Number(0)
    DeclStmt(int sum) → init = Number(0)
    WhileStmt
      condition = BinOp(<)  [Identifier(i), Number(10)]
      body:
        AssignStmt(sum =) → BinOp(+) [Identifier(sum), Identifier(i)]
        AssignStmt(i =)   → BinOp(+) [Identifier(i), Number(1)]
  ```

### 3.3 Tahap 3 — Analisis Semantik (`SemanticAnalyzer`)

Melakukan dua pengecekan dasar menggunakan **symbol table** (Python `dict`):

1. **Deklarasi ganda** — jika sebuah variabel dideklarasikan (`int`) lebih dari satu
   kali, akan muncul `SemanticError`.
2. **Penggunaan variabel yang belum dideklarasikan** — setiap kali sebuah `Identifier`
   dipakai (baik pada sisi kiri `assign`, sisi kanan ekspresi, maupun kondisi `while`),
   analyzer memeriksa apakah nama variabel tersebut sudah ada di symbol table.

Contoh kasus gagal (diuji pada program):

```c
while (x < 5) {
    x = x + 1;
}
```

akan menghasilkan:

```
SemanticError: Variabel 'x' belum dideklarasikan.
```

karena `x` tidak pernah dideklarasikan dengan `int` sebelumnya.

### 3.4 Tahap 4 — Generasi Kode Antara (`TACGenerator`)

* Menelusuri AST secara **post-order** untuk ekspresi: setiap `BinOp` dipecah menjadi
  variabel sementara (*temporary variable*, `t1`, `t2`, ...) mengikuti pola
  **Three-Address Code** (`x = y op z`).
* Untuk `WhileStmt`, digunakan dua **label** (`L_start`, `L_end`) dengan pola TAC
  klasik untuk loop:

  ```
  L_start:
      ifFalse <cond> goto L_end
      <TAC dari body>
      goto L_start
  L_end:
  ```

* **Hasil TAC** untuk program contoh:

  ```
  i = 0
  sum = 0
  L1:
  t1 = i < 10
  ifFalse t1 goto L2
  t2 = sum + i
  sum = t2
  t3 = i + 1
  i = t3
  goto L1
  L2:
  ```

  TAC ini secara langsung merepresentasikan semantik loop `while`: pengecekan kondisi
  di awal setiap iterasi (`t1 = i < 10`), lompat keluar bila kondisi salah
  (`ifFalse t1 goto L2`), eksekusi isi badan loop, lalu kembali ke label awal
  (`goto L1`) sampai kondisi tidak lagi terpenuhi.

---

## 4. Struktur Kode Program

| Bagian | Fungsi/Kelas | Peran |
|---|---|---|
| Leksikal | `tokenize()`, `Token` | Memecah source code menjadi token |
| Sintaksis | `Parser`, `Program`, `DeclStmt`, `AssignStmt`, `WhileStmt`, `BinOp`, `Identifier`, `Number` | Membentuk AST dari token |
| Semantik | `SemanticAnalyzer` | Validasi deklarasi & penggunaan variabel |
| Generasi Kode | `TACGenerator` | Mengubah AST menjadi Three-Address Code |
| Orkestrasi | `WhileCompiler.compile()` | Menjalankan keempat tahap secara berurutan |

---

## 5. Cara Menjalankan

```bash
python3 while_compiler.py
```

Program akan mencetak keluaran dari keempat tahap kompilasi secara berurutan untuk
program contoh (penjumlahan 0..9), diikuti oleh contoh kasus error semantik
(penggunaan variabel `x` yang belum dideklarasikan).

---

## 6. Kesimpulan

Simulasi ini menunjukkan bagaimana sebuah konstruksi `while` diproses melalui
**empat tahap utama kompilasi**:

1. **Leksikal** memecah teks mentah menjadi satuan token yang bermakna.
2. **Sintaksis** menyusun token menjadi struktur pohon (AST) sesuai grammar BNF.
3. **Semantik** memvalidasi kebenaran makna program (deklarasi & penggunaan variabel)
   di luar aturan sintaksis murni.
4. **Generasi Kode Antara** menerjemahkan AST menjadi instruksi Three-Address Code
   yang independen terhadap mesin target, lengkap dengan penanganan variabel
   sementara dan label untuk struktur kontrol loop.

Pendekatan modular (satu kelas per tahap) mempermudah penelusuran alur data dari
*source code* mentah hingga kode antara, sekaligus memperlihatkan bagaimana error
pada tiap tahap (leksikal, sintaksis, semantik) ditangani secara terpisah.
