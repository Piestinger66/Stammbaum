// Rechercheaufgaben (Plan 20). Wie Belege sofort gespeichert – unabhängig vom Formular.
import type { ResearchTask, ResearchTaskInput } from '../types';
import { request } from './client';

export const listResearch = (onlyOpen = false): Promise<ResearchTask[]> =>
  request('GET', onlyOpen ? '/research?open=true' : '/research');
export const researchOf = (personId: number): Promise<ResearchTask[]> =>
  request('GET', `/persons/${personId}/research`);
export const createResearch = (input: ResearchTaskInput): Promise<ResearchTask> =>
  request('POST', '/research', input);
export const updateResearch = (id: number, input: ResearchTaskInput): Promise<ResearchTask> =>
  request('PUT', `/research/${id}`, input);
export const deleteResearch = (id: number): Promise<void> => request('DELETE', `/research/${id}`);
