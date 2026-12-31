// Each illustration is drawn from the same three abstract waveforms.
function arrangement(index) {
  const tint = ["#ffae73", "#b69aff", "#7adabb", "#8fbdff"];
  const ink = ["#974015", "#5723b2", "#006c59", "#184f99"];
  let svg = '<svg viewBox="0 0 330 121" aria-hidden="true">';
  for (let i = 0; i < 33; i++) {
    const x = i * 10 + 5;
    svg += `<path d="M${x} ${i % 4 ? 7 : 1}V11" stroke="#8b8890" stroke-width=".8"/>`;
  }
  const clips = [[[0,158],[161,82],[246,84]], [[0,99],[102,142],[247,83]], [[0,47],[50,130],[183,147]]];
  for (const [row, parts] of clips.entries()) {
    const y = 13 + row * 37;
    const color = row === 2 && index ? 3 : (index + row) % 3;
    for (const [start, width] of parts) {
      svg += `<rect x="${start}" y="${y}" width="${width}" height="34" rx="3" fill="${tint[color]}"/>`;
      let trace = "";
      for (let x = start + 2; x < start + width - 1; x += 1.1) {
        const beat = (x + row * 5) % (row ? 40 : 20);
        const noise = Math.abs(Math.sin(813 * x + row * 4));
        const contour = row === 0 ? Math.exp(-beat / 6) :
          row === 1 ? Math.sin(beat / 40 * Math.PI) ** 2 : Math.abs(Math.sin(x / 16) * Math.cos(x / 27));
        const h = (1 + 14 * contour) * (.35 + noise * .65);
        trace += `M${x.toFixed(1)} ${(y + 17 - h).toFixed(1)}v${(2 * h).toFixed(1)}`;
      }
      svg += `<path stroke="${ink[color]}" stroke-width="1.1" d="${trace}"/>`;
    }
  }
  const x = [104, 215, 147][index];
  return svg + `<path d="M${x-5} 0h10v6l-5 6-5-6z" fill="#211d28"/><path d="M${x} 6V121" stroke="#211d28" stroke-width="1.6"/></svg>`;
}

document.querySelectorAll(".arrangement").forEach((slot, i) => { slot.innerHTML = arrangement(i); });

const buttons = document.querySelectorAll(".choices button");
for (const button of buttons) {
  button.addEventListener("click", () => {
    const shot = document.querySelector(".shot");
    const image = button.getAttribute("aria-controls") === "ableton" ? "live" : "session";
    shot.href = shot.querySelector("img").src = `assets/${image}.png`;
    for (const option of buttons) {
      option.setAttribute("aria-pressed", String(option === button));
      document.getElementById(option.getAttribute("aria-controls")).hidden = option !== button;
    }
  });
}

const repository = "manthan787/dawsync";
const platforms = [
  ["macOS", "Apple Silicon", "macOS-Apple-Silicon.zip"],
  ["macOS", "Intel", "macOS-Intel.zip"],
  ["Windows", "x64 installer", "Windows-x64-Setup.exe"],
  ["Linux", "x86-64 · .deb", "Linux-x86_64.deb"],
  ["Linux", "x86-64 · .tar.gz", "Linux-x86_64.tar.gz"],
  ["REAPER helper", "Lua · .zip", "REAPER-helper.zip"],
];

function showRelease({tag_name, assets}) {
  if (!/^v\d+\.\d+\.\d+$/.test(tag_name)) return;
  const version = tag_name.slice(1);
  const files = document.createDocumentFragment();
  for (const [os, label, suffix] of platforms) {
    const asset = assets.find(a => a.name === `DAWSync-${version}-${suffix}`);
    if (!asset) continue;
    const row = document.createElement("li");
    const link = document.createElement("a");
    link.href = `https://github.com/${repository}/releases/download/${tag_name}/${asset.name}`;
    link.textContent = os;
    const detail = document.createElement("small");
    detail.textContent = label;
    link.append(detail, document.querySelector("#primary svg").cloneNode(true));
    row.append(link);
    files.append(row);
  }
  if (!files.childElementCount) return;
  document.getElementById("files").replaceChildren(files);
  const preview = /^0\.[01]\./.test(version);
  document.getElementById("availability").textContent = preview
    ? `Version ${version} supports Live on Mac and the REAPER helper. Logic Pro, Windows and Linux are in the source preview for 0.2.`
    : `Version ${version} · Choose your platform below. The REAPER helper also comes with every exported project.`;
  const note = document.getElementById("release-note");
  note.textContent = preview ? `v${version} for Mac  ·  ` : `v${version}  ·  macOS, Windows & Linux  ·  Free`;
  if (preview) {
    const source = document.createElement("a");
    source.href = `https://github.com/${repository}/blob/main/docs/DEVELOPMENT.md`;
    source.textContent = "Try the 0.2 source preview";
    note.append(source);
  }
}

// Release links in the HTML remain usable if the API is offline or rate limited.
fetch(`https://api.github.com/repos/${repository}/releases/latest`)
  .then(response => response.ok ? response.json() : null)
  .then(release => { if (release) showRelease(release); })
  .catch(() => {});
