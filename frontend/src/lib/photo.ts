import type { PhotoSignals } from "../types/domain";

// Mede a foto da sala aqui no navegador. Só a grade de 16x12 células sai
// daqui: nela não cabe um rosto, uma placa nem um nome escrito no quadro.

const COLS = 16;
const ROWS = 12;
const MAX_BYTES = 12 * 1024 * 1024;
export const MAX_PHOTOS = 6;

export interface MeasuredPhoto {
  id: string;
  name: string;
  /** Miniatura para o professor conferir. Vive só na memória desta aba. */
  preview: string;
  signals: PhotoSignals;
}

interface FaceDetectorLike {
  detect(image: CanvasImageSource): Promise<unknown[]>;
}

function canvasOf(width: number, height: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) throw new Error("canvas");
  context.imageSmoothingQuality = "high";
  return [canvas, context];
}

async function findFaces(image: CanvasImageSource): Promise<{ checked: boolean; found: number }> {
  const Detector = (window as unknown as {
    FaceDetector?: new (options?: { fastMode?: boolean }) => FaceDetectorLike;
  }).FaceDetector;
  if (!Detector) return { checked: false, found: 0 };
  try {
    const faces = await new Detector({ fastMode: true }).detect(image);
    return { checked: true, found: faces.length };
  } catch {
    return { checked: false, found: 0 };
  }
}

/** Procura rostos numa imagem que vai sair do navegador inteira (orquestração). */
export async function countFaces(file: File): Promise<{ checked: boolean; found: number }> {
  try {
    const bitmap = await createImageBitmap(file);
    try {
      return await findFaces(bitmap);
    } finally {
      bitmap.close();
    }
  } catch {
    return { checked: false, found: 0 };
  }
}

export function photoProblem(file: File): string | null {
  if (!/^image\/(jpeg|png|webp)$/.test(file.type)) {
    return `${file.name} não é uma foto em JPG, PNG ou WebP.`;
  }
  if (file.size > MAX_BYTES) return `${file.name} passa de 12 MB. Envie uma foto menor.`;
  return null;
}

export async function measurePhoto(file: File): Promise<MeasuredPhoto> {
  const bitmap = await createImageBitmap(file);
  try {
    const faces = await findFaces(bitmap);
    // Reduz em dois passos para cada célula ser a média da região, não um ponto.
    const [middle, middleContext] = canvasOf(COLS * 10, ROWS * 10);
    middleContext.drawImage(bitmap, 0, 0, middle.width, middle.height);
    const [, context] = canvasOf(COLS, ROWS);
    context.drawImage(middle, 0, 0, COLS, ROWS);
    const pixels = context.getImageData(0, 0, COLS, ROWS).data;
    const luma: number[] = [];
    const saturation: number[] = [];
    const hue: number[] = [];
    for (let index = 0; index < pixels.length; index += 4) {
      const [r, g, b] = [pixels[index], pixels[index + 1], pixels[index + 2]];
      const max = Math.max(r, g, b);
      const delta = max - Math.min(r, g, b);
      let angle = 0;
      if (delta) {
        if (max === r) angle = ((g - b) / delta) % 6;
        else if (max === g) angle = (b - r) / delta + 2;
        else angle = (r - g) / delta + 4;
      }
      luma.push(Math.round(0.2126 * r + 0.7152 * g + 0.0722 * b));
      saturation.push(max ? Math.round((delta / max) * 255) : 0);
      hue.push(Math.round(angle * 60 + 360) % 360);
    }
    const scale = Math.min(1, 360 / Math.max(bitmap.width, bitmap.height));
    const [thumb, thumbContext] = canvasOf(
      Math.max(1, Math.round(bitmap.width * scale)),
      Math.max(1, Math.round(bitmap.height * scale)),
    );
    thumbContext.drawImage(bitmap, 0, 0, thumb.width, thumb.height);
    return {
      id: `${file.name}-${file.size}-${file.lastModified}`,
      name: file.name,
      preview: thumb.toDataURL("image/jpeg", 0.7),
      signals: {
        width: bitmap.width,
        height: bitmap.height,
        luma,
        saturation,
        hue,
        faces_checked: faces.checked,
        faces_found: faces.found,
      },
    };
  } finally {
    bitmap.close();
  }
}
