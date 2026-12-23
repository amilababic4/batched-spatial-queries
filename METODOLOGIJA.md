# Kako je računato?

## Skaliranje V8 i V9

V8 pretražuje KD-stablo s baketima, a V9 koristi Brute Force. Svaki test obrađuje 14 000 upita nad 200 000 tačaka. Mjeri se obrada upita i upis rezultata na već pripremljenim podacima. Provjera ID-jeva slijedi nakon zaustavljanja mjerača.

Za svaki algoritam ispitano je 1, 2, 4, 8, 12 i 16 niti, sa i bez vezivanja za logičke procesore. U svakom krugu sve konfiguracije obrađuju iste upite nasumičnim redoslijedom konfiguracija. U sljedećem krugu mijenja se skup upita.

Prvi prolaz svake konfiguracije služi za zagrijavanje i izostavlja se iz računa. U jednoj seriji po algoritmu ostaje 6 × 2 × 21 = 252 mjerenja, uz 12 zagrijavanja. Ryzen V8 koristi seriju A za osnovno poređenje. B i C su zasebne provjere ponovljivosti.

## Medijan i kvartili

Tₙ je medijan za n niti. Kada se 21 vrijeme poreda od najmanjeg do najvećeg, uzima se 11. vrijednost. Tako pojedinačna vrlo spora pokretanja manje utiču na rezultat nego kod aritmetičke sredine.

Q1 je 6. vrijednost, a Q3 je 16. vrijednost. Raspon Q1–Q3 prikazuje srednjih 50 % mjerenja. Najkraći medijan označava najbržu izmjerenu konfiguraciju u toj seriji. Mala razlika sama po sebi ne potvrđuje trajnu prednost.

## Formule

Ubrzanje Sₙ = T₁ / Tₙ. T₁ je vrijeme jedne niti za isti algoritam, procesor, seriju i način vezivanja.

Efikasnost Eₙ = 100 × Sₙ / n (%). Ona opisuje koliko se ubrzanje približava idealnom linearnom ubrzanju. Opterećenje procesora se mjeri zasebno.

Propusnost = 14 000 × 1 000 / Tₙ upita u sekundi, kada je Tₙ u milisekundama. Prosječno vrijeme po upitu = Tₙ / 14 u mikrosekundama.

Udio čekanja niti = 100 × čekanje / (rad + čekanje). Vremena različitih niti se preklapaju pa se njihovim sabiranjem ne dobija ukupno trajanje testa.

Promjena u odnosu na Intel = 100 × (Ryzen / Intel − 1) za istu mjeru. Kod vremena negativan rezultat znači kraće trajanje na Ryzenu. Razlika dva procenta direktnim oduzimanjem izražava se u procentnim poenima.

Ušteda vremena = 100 × (staro vrijeme − novo vrijeme) / staro vrijeme.

## Primjer i ostali testovi

Ako jedna nit traje 20 ms, a četiri niti 6,25 ms, ubrzanje je 20 / 6,25 = 3,2×. Efikasnost je 100 × 3,2 / 4 = 80 %. Ovo je ilustrativan primjer.

Pravilo od 21 mjerenja odnosi se na tabele skaliranja V8 i V9. Za Ryzen V0–V6 prikazan je medijan pet pokretanja. Dugi testovi koriste ukupna vremena za navedeni broj grupa. Vrijeme po grupi dobija se dijeljenjem ukupnog vremena brojem grupa.
