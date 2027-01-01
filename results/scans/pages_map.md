# Карта страниц Yale -> фолио (по CSV оператора, авторитетная)

Страниц: 213; с фолио: 204 (single 185, разворотов 5, частей 11, смешанных 3, без фолио 9).
Сторон с фолио: 204; сторон в каноне ZL3b: 202.
Фолио в наборе: 204 (сторон 204+).

**Утраченные листы (нет в цифровой коллекции): 12, 59, 60, 61, 62, 63, 64, 74, 91, 92, 97, 98, 109, 110** (14 листов = 28 сторон; стандартный список отсутствующих листов MS 408).

Канон без CSV: —; CSV без канона: ['f85v', 'f86r'] (розетки f85v/f86r — без текста).

Расхождений с прежней NCC-картой: 93 (первое: page121.jpg: f67r1 → ['f67r']); причина — канон ZL3b делит фолд-ауты f67/f68 на панели (f67r1, f68v3…), а Yale снимает лист целиком; хвост прежней карты (page207+ → f107r+) был ошибочен: там форзацы/обрезы/корешок.

NCC-спот-проверка: 9/9 совпадений с эталонами docs/

## Именование в data/raw/pages_hi

- `f1r.jpg` — обычная сторона;
- разворот (1 изображение = 2 стороны): файл под **обоими** именами (`f69v.jpg`, `f70r.jpg`) + `f69v+f70r.spread.jpg`; кроп половин — отдельно;
- части (`part1`/`part2`): фолд-ауты f70v, f72v, f85r/f86v, f89v, f90v — сторона снята двумя-тремя изображениями.

| страница | фолио | тип | примечание |
|---|---|---|---|
| 1 | — | nonfolio | front cover (передняя обложка) |
| 2 | — | nonfolio | inside front cover (внутренняя сторона передней обложки) |
| 3 | f1r | single |  |
| 4 | f1v | single |  |
| 5 | f2r | single |  |
| 6 | f2v | single |  |
| 7 | f3r | single |  |
| 8 | f3v | single |  |
| 9 | f4r | single |  |
| 10 | f4v | single |  |
| 11 | f5r | single |  |
| 12 | f5v | single |  |
| 13 | f6r | single |  |
| 14 | f6v | single |  |
| 15 | f7r | single |  |
| 16 | f7v | single |  |
| 17 | f8r | single |  |
| 18 | f8v | single |  |
| 19 | f9r | single |  |
| 20 | f9v | single |  |
| 21 | f10r | single |  |
| 22 | f10v | single |  |
| 23 | f11r | single |  |
| 24 | f11v | single |  |
| 25 | f13r | single |  |
| 26 | f13v | single |  |
| 27 | f14r | single |  |
| 28 | f14v | single |  |
| 29 | f15r | single |  |
| 30 | f15v | single |  |
| 31 | f16r | single |  |
| 32 | f16v | single |  |
| 33 | f17r | single |  |
| 34 | f17v | single |  |
| 35 | f18r | single |  |
| 36 | f18v | single |  |
| 37 | f19r | single |  |
| 38 | f19v | single |  |
| 39 | f20r | single |  |
| 40 | f20v | single |  |
| 41 | f21r | single |  |
| 42 | f21v | single |  |
| 43 | f22r | single |  |
| 44 | f22v | single |  |
| 45 | f23r | single |  |
| 46 | f23v | single |  |
| 47 | f24r | single |  |
| 48 | f24v | single |  |
| 49 | f25r | single |  |
| 50 | f25v | single |  |
| 51 | f26r | single |  |
| 52 | f26v | single |  |
| 53 | f27r | single |  |
| 54 | f27v | single |  |
| 55 | f28r | single |  |
| 56 | f28v | single |  |
| 57 | f29r | single |  |
| 58 | f29v | single |  |
| 59 | f30r | single |  |
| 60 | f30v | single |  |
| 61 | f31r | single |  |
| 62 | f31v | single |  |
| 63 | f32r | single |  |
| 64 | f32v | single |  |
| 65 | f33r | single |  |
| 66 | f33v | single |  |
| 67 | f34r | single |  |
| 68 | f34v | single |  |
| 69 | f35r | single |  |
| 70 | f35v | single |  |
| 71 | f36r | single |  |
| 72 | f36v | single |  |
| 73 | f37r | single |  |
| 74 | f37v | single |  |
| 75 | f38r | single |  |
| 76 | f38v | single |  |
| 77 | f39r | single |  |
| 78 | f39v | single |  |
| 79 | f40r | single |  |
| 80 | f40v | single |  |
| 81 | f41r | single |  |
| 82 | f41v | single |  |
| 83 | f42r | single |  |
| 84 | f42v | single |  |
| 85 | f43r | single |  |
| 86 | f43v | single |  |
| 87 | f44r | single |  |
| 88 | f44v | single |  |
| 89 | f45r | single |  |
| 90 | f45v | single |  |
| 91 | f46r | single |  |
| 92 | f46v | single |  |
| 93 | f47r | single |  |
| 94 | f47v | single |  |
| 95 | f48r | single |  |
| 96 | f48v | single |  |
| 97 | f49r | single |  |
| 98 | f49v | single |  |
| 99 | f50r | single |  |
| 100 | f50v | single |  |
| 101 | f51r | single |  |
| 102 | f51v | single |  |
| 103 | f52r | single |  |
| 104 | f52v | single |  |
| 105 | f53r | single |  |
| 106 | f53v | single |  |
| 107 | f54r | single |  |
| 108 | f54v | single |  |
| 109 | f55r | single |  |
| 110 | f55v | single |  |
| 111 | f56r | single |  |
| 112 | f56v | single |  |
| 113 | f57r | single |  |
| 114 | f57v | single |  |
| 115 | f58r | single |  |
| 116 | f58v | single |  |
| 117 | f65r | single |  |
| 118 | f65v | single |  |
| 119 | f66r | single |  |
| 120 | f66v | single |  |
| 121 | f67r | single |  |
| 122 | f67v | single |  |
| 123 | f68r | single |  |
| 124 | f68v | single |  |
| 125 | f69r | single |  |
| 126 | f69v,f70r | spread | one image: full opening (разворот целиком) |
| 127 | f70v | part | part 1 (лучшая половина разворота) |
| 128 | f70v | part | part 2 |
| 129 | f71r | single |  |
| 130 | f71v,f72r | spread | one image: full opening |
| 131 | f72v | part | part 1 |
| 132 | f72v | part | part 2 |
| 133 | f73r | single |  |
| 134 | f73v | single |  |
| 135 | f75r | single |  |
| 136 | f75v | single |  |
| 137 | f76r | single |  |
| 138 | f76v | single |  |
| 139 | f77r | single |  |
| 140 | f77v | single |  |
| 141 | f78r | single |  |
| 142 | f78v | single |  |
| 143 | f79r | single |  |
| 144 | f79v | single |  |
| 145 | f80r | single |  |
| 146 | f80v | single |  |
| 147 | f81r | single |  |
| 148 | f81v | single |  |
| 149 | f82r | single |  |
| 150 | f82v | single |  |
| 151 | f83r | single |  |
| 152 | f83v | single |  |
| 153 | f84r | single |  |
| 154 | f84v | single |  |
| 155 | f85r | part | part 1 |
| 156 | f85r,f86v | mixedpart | part: f85r (part 2) + f86v (part 1) |
| 157 | f86v | part | part 2 |
| 158 | f85v,f86r | spread | Rosettes (розетки): one image, full spread |
| 159 | f87r | single |  |
| 160 | f87v | single |  |
| 161 | f88r | single |  |
| 162 | f88v,f89r | spread | one image: full opening |
| 163 | f89v | part | part 1 |
| 164 | f89v,f90r | mixedpart | part: f89v (part 2) + f90r |
| 165 | f90r | single |  |
| 166 | f90v | part | part (одна часть, вторая сторона отсутствует) |
| 167 | f93r | single |  |
| 168 | f93v | single |  |
| 169 | f94r | single |  |
| 170 | f94v | single |  |
| 171 | f95r | single |  |
| 172 | f95v | single |  |
| 173 | f96r | single |  |
| 174 | f96v | single |  |
| 175 | f99r | single |  |
| 176 | f99v | single |  |
| 177 | f100r | single |  |
| 178 | f100v,f101r | spread | one image: full opening |
| 179 | f101v | part | part 1 |
| 180 | f101v,f102r | mixedpart | part: f101v (part 2) + f102r |
| 181 | f102v | part | part 1 |
| 182 | f102v | part | part 2 |
| 183 | f103r | single |  |
| 184 | f103v | single |  |
| 185 | f104r | single |  |
| 186 | f104v | single |  |
| 187 | f105r | single |  |
| 188 | f105v | single |  |
| 189 | f106r | single |  |
| 190 | f106v | single |  |
| 191 | f107r | single |  |
| 192 | f107v | single |  |
| 193 | f108r | single |  |
| 194 | f108v | single |  |
| 195 | f111r | single |  |
| 196 | f111v | single |  |
| 197 | f112r | single |  |
| 198 | f112v | single |  |
| 199 | f113r | single |  |
| 200 | f113v | single |  |
| 201 | f114r | single |  |
| 202 | f114v | single |  |
| 203 | f115r | single |  |
| 204 | f115v | single |  |
| 205 | f116r | single |  |
| 206 | f116v | single |  |
| 207 | — | nonfolio | back flyleaf (задний форзац, лицевая сторона) |
| 208 | — | nonfolio | back flyleaf / inside back cover |
| 209 | — | nonfolio | head (головка) |
| 210 | — | nonfolio | tail (хвостик) |
| 211 | — | nonfolio | fore-edge (форрез) |
| 212 | — | nonfolio | spine (корешок) |
| 213 | — | nonfolio | back cover (задняя обложка) |