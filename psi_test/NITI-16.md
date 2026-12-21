# Skaliranje na 1, 2, 4, 8, 12 i 16 niti

Za ovu seriju pokrenuti psi_test/pin16.cmd u kopiji raspakovane arhive. Potrebni su Windows x64, AVX2, VS 2022 Community C++ i Python 3. Rezultati ove serije su PSI-16.csv i affinity16.csv. Ranija mjerenja su zasebna. Provjerava se veličina tima i potpunost rezultata prema BulkIdIndex u svakom prolazu.

Intel i5-1145G7 sa 4 fizičke jezgre i 8 logičkih procesora. Clustered, 200.000 tačaka, sjeme 42. Nakon zagrijavanja slijedi 21 serija po 14.000 novih pravougaonika širine 0,1, sjeme 66000 do 66020. Redoslijed konfiguracija mijenja se u svakoj seriji. Mjerenje obuhvata pripremu upita, pretragu i upis svih ID-jeva na izgrađenom indeksu s ponovnom upotrebom memorije. List 64, mreža 8 × 8, blok 64, četiri dijela pripreme.

Pin 0 koristi Windows raspoređivanje. Pin 1 prvo raspoređuje po jednu nit po fizičkoj jezgri, zatim preostale logičke procesore, a od devete niti ciklično ponavlja redoslijed. Svaka nit postavlja i vraća afinitet unutar iste OpenMP regije. Trošak je uključen u mjerenje. Ubrzanje je omjer medijana za jednu i p niti unutar istog režima. Q1 i Q3 su inkluzivni kvartili. Rep -1 je zagrijavanje.
