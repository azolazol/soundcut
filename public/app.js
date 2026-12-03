const wave = document.querySelector(".wave");
const heights = [7, 10, 8, 16, 23, 12, 31, 42, 26, 54, 38, 61, 30, 44, 23, 34, 17, 25, 13, 17, 8, 11, 6];
for (const height of heights) {
  const bar = document.createElement("i");
  bar.style.setProperty("--h", `${height}px`);
  bar.style.setProperty("--alpha", Math.min(1, .28 + height / 65));
  wave.append(bar);
}

const form = document.querySelector("#extract");
const input = document.querySelector("#url");
const status = document.querySelector("#status");
const submit = document.querySelector("#submit");
const result = document.querySelector("#result");
const download = document.querySelector("#download");
const player = document.querySelector("#player");
const fileInput = document.querySelector("#video");
const filePanel = fileInput.closest("details");
filePanel.addEventListener("toggle", () => {
  input.required = !filePanel.open;
  input.disabled = filePanel.open;
  document.querySelector("#paste").disabled = filePanel.open;
  fileInput.required = filePanel.open;
});
let objectUrl;

function show(message, error = false) {
  status.hidden = false;
  status.dataset.error = error;
  status.textContent = message;
}

document.querySelector("#paste").addEventListener("click", async () => {
  try {
    input.value = (await navigator.clipboard.readText()).trim();
  } catch {
    show("링크 입력란에 직접 붙여넣어 주세요.");
  }
  input.focus();
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled) return;
  submit.disabled = true;
  result.hidden = true;
  if (objectUrl) {
    player.pause();
    player.removeAttribute("src");
    player.load();
    URL.revokeObjectURL(objectUrl);
    objectUrl = undefined;
  }
  show("오디오를 추출하고 있습니다. 영상 길이에 따라 몇 분 걸릴 수 있습니다.");
  const format = new FormData(form).get("format");
  try {
    const file = filePanel.open ? fileInput.files[0] : null;
    if (file && file.size > 100 * 1024 * 1024) {
      show("100MB 이하의 영상 파일을 선택해 주세요.", true);
      return;
    }
    const response = file
      ? await fetch(`/api/upload?format=${format}`, {method: "POST", body: file})
      : await fetch("/api/extract", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({url: input.value, format}),
      });
    if (!response.ok) {
      const details = await response.json().catch(() => null);
      show(details?.error ?? "추출 요청을 완료하지 못했습니다. 잠시 후 다시 시도해 주세요.", true);
      return;
    }
    objectUrl = URL.createObjectURL(await response.blob());
    player.src = objectUrl;
    download.href = objectUrl;
    download.download = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1] ?? `audio.${format}`;
    result.hidden = false;
    show("오디오 추출이 완료되었습니다.");
  } catch {
    show("서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.", true);
  } finally {
    submit.disabled = false;
  }
});
