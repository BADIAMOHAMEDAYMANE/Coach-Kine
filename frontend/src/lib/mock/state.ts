// État écrit par le mode mock dans l'onglet (voir tab-store.ts) : vidéos envoyées, commentaires du kiné et
// programmes modifiés. Le fichier vidéo lui-même n'est jamais conservé.
import type { CommentOut, Exercise, Program } from "@/types/contracts";
import { clearList, readList, writeList } from "./tab-store";

export interface MockUpload {
  id: string;
  patient_id: string;
  exercise: Exercise;
  uploaded_at: string;
  duration_s: number | null;
}

const UPLOADS = "coach-kine-mock-uploads";
const COMMENTS = "coach-kine-mock-comments";
const PROGRAMS = "coach-kine-mock-programs";

export function listUploads(): MockUpload[] {
  return readList<MockUpload>(UPLOADS);
}

export function addUpload(upload: MockUpload): void {
  writeList(UPLOADS, [upload, ...listUploads()]);
}

/** Commentaires ajoutés par le kiné en mode mock (s'ajoutent à ceux des exemples). */
export function listAddedComments(): CommentOut[] {
  return readList<CommentOut>(COMMENTS);
}

export function addComment(comment: CommentOut): void {
  writeList(COMMENTS, [...listAddedComments(), comment]);
}

/** Programmes enregistrés par le kiné en mode mock (remplacent ceux de seed.json). */
export function listSavedPrograms(): Program[] {
  return readList<Program>(PROGRAMS);
}

export function saveProgram(program: Program): void {
  writeList(PROGRAMS, [...listSavedPrograms().filter((p) => p.patient_id !== program.patient_id), program]);
}

/** Vide l'état écrit par le mock (tests). */
export function clearMockState(): void {
  clearList(UPLOADS);
  clearList(COMMENTS);
  clearList(PROGRAMS);
}
