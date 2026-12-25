// International Chronostratigraphic Chart v2026/06 (ICS): start and end of each
// period in million years before today, with the chart's official colours.
export const ERAS = [
  {
    id: "paleozoic", from: 538.8, to: 251.902, color: "#99C08D",
    name: { tr: "Paleozoyik", en: "Paleozoic" },
    life: { tr: "eski yaşam", en: "ancient life" },
    story: {
      tr: "Deniz canlıları çeşitlendi. Bitkiler ve hayvanlar karaya yayıldı, ilk ormanlar oluştu.",
      en: "Sea life diversified. Plants and animals spread onto land, and the first forests grew.",
    },
  },
  {
    id: "mesozoic", from: 251.902, to: 66, color: "#67C5CA",
    name: { tr: "Mezozoyik", en: "Mesozoic" },
    life: { tr: "orta yaşam", en: "middle life" },
    story: {
      tr: "Dinozorlar ortaya çıktı ve çeşitlendi. Pangea süperkıtası parçalandı.",
      en: "Dinosaurs appeared and diversified. The supercontinent Pangaea broke apart.",
    },
  },
  {
    id: "cenozoic", from: 66, to: 0, color: "#F2F91D",
    name: { tr: "Senozoyik", en: "Cenozoic" },
    life: { tr: "yeni yaşam", en: "recent life" },
    story: {
      tr: "Memeliler çeşitlendi. Son bölümünde buzullar tekrar tekrar büyüdü ve insanlar yayıldı.",
      en: "Mammals diversified. Late in this era ice sheets grew again and again, and humans spread.",
    },
  },
];

// Not a period and not an era: three eons, the longest part of Earth history.
export const BEFORE = {
  id: "precambrian", from: 4567, to: 538.8, color: "#F74370",
  name: { tr: "Prekambriyen", en: "Precambrian" },
  life: { tr: "Kambriyen öncesi", en: "before the Cambrian" },
  when: { tr: "4,6 milyar–539 milyon yıl önce", en: "4.6 billion–539 million years ago" },
  story: {
    tr: "Hadeen, Arkeen ve Proterozoyik eonları: Dünya tarihinin yaklaşık %88’i. İlk yaşam başladı, atmosferde oksijen arttı, çok hücreli canlılar gelişti.",
    en: "The Hadean, Archean and Proterozoic Eons: about 88% of Earth’s history. Life began, oxygen built up in the air, and living things with many cells developed.",
  },
};

export const PERIODS = [
  { id: "cambrian", era: "paleozoic", name: { tr: "Kambriyen", en: "Cambrian" }, from: 538.8, to: 486.85, color: "#7FA056" },
  { id: "ordovician", era: "paleozoic", name: { tr: "Ordovisiyen", en: "Ordovician" }, from: 486.85, to: 443.1, color: "#009270" },
  { id: "silurian", era: "paleozoic", name: { tr: "Silüriyen", en: "Silurian" }, from: 443.1, to: 419.62, color: "#B3E1B6" },
  { id: "devonian", era: "paleozoic", name: { tr: "Devoniyen", en: "Devonian" }, from: 419.62, to: 358.86, color: "#CB8C37" },
  { id: "carboniferous", era: "paleozoic", name: { tr: "Karbonifer", en: "Carboniferous" }, from: 358.86, to: 298.9, color: "#67A599" },
  { id: "permian", era: "paleozoic", name: { tr: "Permiyen", en: "Permian" }, from: 298.9, to: 251.902, color: "#F04028" },
  { id: "triassic", era: "mesozoic", name: { tr: "Triyas", en: "Triassic" }, from: 251.902, to: 201.4, color: "#812B92" },
  { id: "jurassic", era: "mesozoic", name: { tr: "Jura", en: "Jurassic" }, from: 201.4, to: 143.1, color: "#34B2C9" },
  { id: "cretaceous", era: "mesozoic", name: { tr: "Kretase", en: "Cretaceous" }, from: 143.1, to: 66, color: "#7FC64E" },
  { id: "paleogene", era: "cenozoic", name: { tr: "Paleojen", en: "Paleogene" }, from: 66, to: 23.04, color: "#FD9A52" },
  { id: "neogene", era: "cenozoic", name: { tr: "Neojen", en: "Neogene" }, from: 23.04, to: 2.58, color: "#FFE619" },
  { id: "quaternary", era: "cenozoic", name: { tr: "Kuvaterner", en: "Quaternary" }, from: 2.58, to: 0, color: "#F9F97F" },
];
