// Einstellungen der App (im Backend in der Datenbank gespeichert, siehe Plan 4).
import type { Appearance } from '../theme/styles';
import { request } from './client';

export const getAppearance = (): Promise<Appearance> => request('GET', '/settings/appearance');

export const saveAppearance = (appearance: Appearance): Promise<Appearance> =>
  request('PUT', '/settings/appearance', appearance);
