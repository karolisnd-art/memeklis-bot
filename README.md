# memeklis Instagram botas

Botas pats kelia video į Instagram kaip **Reels** suplanuotu laiku, su aprašymu ir pirmu komentaru.
Veikia nemokamai per GitHub Actions: tavo kompiuteris gali būti išjungtas.

Naudojamas **oficialus Instagram API**, todėl paskyrai neiškyla blokavimo rizika, kaip su botais, kurie prisijungia slaptažodžiu.

## Kaip tai veikia

- `queue.json`: eilė, kurioje kiekvienam video nurodytas laikas (Vilniaus), failas, aprašymas ir pirmas komentaras.
- `videos/`: patys video failai.
- `posted.json`: botas čia pažymi, kas jau paskelbta (pildosi automatiškai).
- Kas 30 min. GitHub paleidžia `bot.py`. Jei atėjo kurio nors video laikas, botas jį įkelia. Vienu kartu keliamas tik vienas video.

Eilėje jau yra 17 video nuo gruodžio 10 d. iki gruodžio 23 d.

---

## Paruošimas (vieną kartą, ~30 min.)

### 1. Instagram paskyra
Instagram programėlėje: **Nustatymai → Paskyros tipas ir įrankiai → Perjungti į profesionalią paskyrą** (pasirink „Kūrėjas“). Tai nemokama.
Jei Instagram paprašys, susiek paskyrą su Facebook puslapiu.

### 2. Meta programėlė ir tokenas
1. Eik į <https://developers.facebook.com/apps> ir spausk **Create app**.
2. Paskirtį pasirink **„Manage messaging & content on Instagram“** (Instagram API).
3. Atsidariusiame lange rinkis **„API setup with Instagram login“**.
4. Skiltyje **Generate access tokens** pridėk savo Instagram paskyrą ir prisijunk.
   Leidimai turi būti: `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_comments`.
5. Nukopijuok:
   - **Instagram account ID** (skaičius prie paskyros) → tai bus `IG_USER_ID`
   - **Access token** → tai bus `IG_ACCESS_TOKEN`

Kol programėlė veikia „Development“ režimu, ji gali kelti tik į tavo paties paskyrą. Tau to ir reikia, Meta patikrinimo („App Review“) nereikės.

### 3. GitHub repozitorija
1. Susikurk paskyrą <https://github.com>, jei dar neturi.
2. Spausk **New repository**, pavadinimas `memeklis-bot`, tipas **Public**.
3. Spausk **uploading an existing file** ir įmesk visus failus iš šio aplanko, kartu su `videos/` aplanku.
4. Aplanką `.github` naršyklė dažnai praleidžia, nes jo pavadinimas prasideda tašku. Patikrink, ar jis atsirado. Jei ne:
   **Add file → Create new file**, pavadinime įrašyk `.github/workflows/post.yml` ir įklijuok to failo turinį. Tą patį padaryk su `refresh-token.yml`.

### 4. Vieša nuoroda video failams (GitHub Pages)
Instagram video pasiima iš viešos nuorodos.
1. Repozitorijoje: **Settings → Pages → Branch: `main` / `(root)` → Save**.
2. Po minutės video bus pasiekiami adresu:
   `https://TAVO-VARDAS.github.io/memeklis-bot/videos/`
   Patikrink naršyklėje, ar atsidaro, pvz., `.../videos/F1_aciu_giminems.mp4`.

### 5. Slapti duomenys
Repozitorijoje: **Settings → Secrets and variables → Actions**.
- Skiltyje **Secrets** spausk **New repository secret** ir sukurk:
  - `IG_USER_ID`
  - `IG_ACCESS_TOKEN`
- Skiltyje **Variables** spausk **New repository variable** ir sukurk:
  - `VIDEO_BASE_URL` = `https://TAVO-VARDAS.github.io/memeklis-bot/videos/`

### 6. Paleidimas
1. Atsidaryk skirtuką **Actions** ir, jei paprašys, įjunk workflows.
2. Pasirink **Instagram Reels botas → Run workflow**. Jei kurio nors video laikas jau atėjo, botas jį įkels iš karto.
3. Spausk ant paleidimo ir žiūrėk žurnalą: turi pasirodyti „paskelbta!“.

Toliau botas veiks pats kas 30 min.

---

## Kasdienis naudojimas

**Pridėti naują video:**
1. Įkelk `.mp4` į `videos/` aplanką.
2. `queue.json` faile pridėk įrašą:
```json
{
  "time": "2026-12-24T16:00",
  "file": "naujas_video.mp4",
  "caption": "aprašymas 😭\n\n#lietuva #pov #reels",
  "comment": "klausimas komentarams? 👇"
}
```
Laikas nurodomas Vilniaus laiku.

**Pakeisti laiką ar aprašymą:** redaguok `queue.json` tiesiai GitHub'e (pieštuko ikonėlė).

**Sustabdyti botą:** **Actions → Instagram Reels botas → ⋯ → Disable workflow**.

**Patikrinti savo kompiuteryje, nieko nekeliant:**
```
pip install requests
python bot.py --list      # visa eilė ir kas jau paskelbta
python bot.py --dry-run   # ką botas keltų dabar
```

## Tokeno galiojimas
Instagram tokenas galioja **60 dienų**. Workflow „Pratęsti Instagram tokeną“ kas pirmadienį jį pratęsia.

Kartais Instagram, pratęsdamas tokeną, grąžina naują jo versiją. Kad botas ją įsirašytų pats, sukurk dar vieną secret `GH_PAT`: tai GitHub asmeninis tokenas (Settings → Developer settings → Fine-grained token) su teise „Secrets: Read and write“ šiai repozitorijai. Be `GH_PAT` kartą per du mėnesius tiesiog sugeneruok naują tokeną (2 žingsnis) ir įklijuok jį į `IG_ACCESS_TOKEN`.

## Ribos
- Instagram per API leidžia iki 100 įrašų per parą. Tau to užteks su kaupu.
- Video turi būti nuo 3 iki 90 sek., vertikalus (9:16). Tavo video atitinka.
- Trendinės Instagram muzikos per API pridėti negalima. Ją pridėti galima tik programėlėje.
