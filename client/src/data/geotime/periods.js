// International Chronostratigraphic Chart v2026/06 (ICS): start and end of each
// period in million years before today, with the chart's official colours.
export const ERAS = [
  { id: "paleozoic", name: { tr: "Paleozoyik", en: "Paleozoic" } },
  { id: "mesozoic", name: { tr: "Mezozoyik", en: "Mesozoic" } },
  { id: "cenozoic", name: { tr: "Senozoyik", en: "Cenozoic" } },
];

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
