export function canCaptureTab() {
  return Boolean(navigator.mediaDevices?.getDisplayMedia);
}

export async function captureTab() {
  const stream = await navigator.mediaDevices.getDisplayMedia({
    video: { displaySurface: "browser" },
    audio: false,
  });
  const video = document.createElement("video");
  let timer: number | undefined;
  try {
    const track = stream.getVideoTracks()[0];
    if (track?.getSettings().displaySurface !== "browser") {
      throw Error("Choose a browser tab in the share picker.");
    }
    video.muted = true;
    video.srcObject = stream;
    await Promise.race([
      video.play(),
      new Promise<never>((_, reject) => {
        timer = window.setTimeout(
          () => reject(Error("The tab did not supply a frame.")),
          10000,
        );
      }),
    ]);
    const width = video.videoWidth;
    const height = video.videoHeight;
    if (Math.min(width, height) < 512 || width * height > 2_000_000) {
      throw Error(
        "Resize the tab viewport to at least 512 × 512 and at most two megapixels.",
      );
    }
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d")!.drawImage(video, 0, 0);
    const blob = await new Promise<Blob>((resolve, reject) =>
      canvas.toBlob(
        (value) =>
          value
            ? resolve(value)
            : reject(Error("Could not create a screenshot.")),
        "image/png",
      ),
    );
    if (blob.size > 10 * 1024 * 1024)
      throw Error("The screenshot is larger than 10 MB.");
    return {
      file: new File([blob], "actual-browser-tab.png", { type: "image/png" }),
      metadata: {
        source: "browser-tab",
        viewport: { width, height },
        captured_at: new Date().toISOString(),
      },
    };
  } finally {
    window.clearTimeout(timer);
    video.srcObject = null;
    stream.getTracks().forEach((track) => track.stop());
  }
}
