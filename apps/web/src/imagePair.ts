export type CropAnchor = "top-left" | "center";
export type Size = { width: number; height: number };
export type PairGeometry = {
  anchor: CropAnchor;
  originals: [Size, Size];
  crops: { x: number; y: number; width: number; height: number }[];
  scale: number;
  content: Size;
  output: Size;
};

export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_SOURCE_PIXELS = 80_000_000;

export function planPair(
  expected: Size,
  actual: Size,
  anchor: CropAnchor,
): PairGeometry {
  for (const size of [expected, actual]) {
    if (
      !Number.isSafeInteger(size.width) ||
      !Number.isSafeInteger(size.height) ||
      Math.min(size.width, size.height) < 1 ||
      size.width * size.height > MAX_SOURCE_PIXELS
    )
      throw Error(
        "Choose images with valid dimensions, up to 80 megapixels each.",
      );
  }
  const width = Math.min(expected.width, actual.width);
  const height = Math.min(expected.height, actual.height);
  const scale = Math.min(
    1,
    2048 / Math.max(width, height),
    Math.sqrt(2_000_000 / (width * height)),
  );
  const content = {
    width: Math.max(1, Math.floor(width * scale)),
    height: Math.max(1, Math.floor(height * scale)),
  };
  return {
    anchor,
    originals: [
      { width: expected.width, height: expected.height },
      { width: actual.width, height: actual.height },
    ],
    crops: [expected, actual].map((size) => ({
      x: anchor === "center" ? Math.floor((size.width - width) / 2) : 0,
      y: anchor === "center" ? Math.floor((size.height - height) / 2) : 0,
      width,
      height,
    })),
    scale,
    content,
    output: {
      width: Math.max(512, content.width),
      height: Math.max(512, content.height),
    },
  };
}

export function captureViewport(size: Size): Size {
  const width = Math.max(320, Math.min(4096, size.width));
  return {
    width,
    height: Math.max(
      320,
      Math.min(size.height, 4096, Math.floor(2_000_000 / width)),
    ),
  };
}

export async function readScreenshot(file: File): Promise<ImageBitmap> {
  if (!file.size || file.size > MAX_UPLOAD_BYTES)
    throw Error("Choose an image up to 50 MB.");
  if (!["image/png", "image/jpeg"].includes(file.type))
    throw Error("Upload PNG or JPEG images.");
  try {
    const image = await createImageBitmap(file);
    if (image.width * image.height > MAX_SOURCE_PIXELS) {
      image.close();
      throw Error("Choose an image up to 80 megapixels.");
    }
    return image;
  } catch (error) {
    throw Error(
      error instanceof Error && error.message.includes("80 megapixels")
        ? error.message
        : "The image could not be read. Choose a valid PNG or JPEG.",
    );
  }
}

export async function prepareImages(files: [File, File], anchor: CropAnchor) {
  const images: ImageBitmap[] = [];
  try {
    for (const file of files) images.push(await readScreenshot(file));
    const geometry = planPair(images[0], images[1], anchor);
    const prepared: File[] = [];
    for (let i = 0; i < images.length; i++) {
      const canvas = document.createElement("canvas");
      canvas.width = geometry.output.width;
      canvas.height = geometry.output.height;
      const context = canvas.getContext("2d");
      if (!context) throw Error("The browser could not prepare this image.");
      context.fillStyle = "white";
      context.fillRect(0, 0, canvas.width, canvas.height);
      const crop = geometry.crops[i];
      context.drawImage(
        images[i],
        crop.x,
        crop.y,
        crop.width,
        crop.height,
        0,
        0,
        geometry.content.width,
        geometry.content.height,
      );
      const blob = await new Promise<Blob>((resolve, reject) =>
        canvas.toBlob(
          (value) =>
            value ? resolve(value) : reject(Error("Image preparation failed.")),
          "image/png",
        ),
      );
      if (blob.size > 10 * 1024 * 1024)
        throw Error("The prepared image exceeds the 10 MB inference limit.");
      prepared.push(
        new File([blob], i ? "actual-aligned.png" : "expected-aligned.png", {
          type: "image/png",
        }),
      );
    }
    return { files: prepared as [File, File], geometry };
  } finally {
    images.forEach((image) => image.close());
  }
}
