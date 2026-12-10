import { APIRequestContext, Page, expect } from '@playwright/test';
import { randomUUID } from 'crypto';

export const API_URL = (process.env.API_URL ?? 'http://localhost:3303').replace(/\/$/, '');
export const PASSWORD = 'senha123';

export type TestUser = { email: string; password: string; token: string };

export function uniqueEmail(prefix = 'ui'): string {
  return `${prefix}.${randomUUID().slice(0, 12)}@teste.com`;
}

export function uniqueTitle(base: string): string {
  return `${base} ${randomUUID().slice(0, 6)}`;
}

/** Cria um usuário direto pela API: cada teste tem seus próprios dados. */
export async function createUser(request: APIRequestContext): Promise<TestUser> {
  const email = uniqueEmail();
  const res = await request.post(`${API_URL}/auth/signup`, { data: { email, password: PASSWORD } });
  expect(res.status(), await res.text()).toBe(201);
  const { acces_token } = await res.json();
  return { email, password: PASSWORD, token: acces_token };
}

export async function createMovie(
  request: APIRequestContext,
  user: TestUser,
  movie: Partial<Record<'title' | 'overview' | 'homepage' | 'imgUrl' | 'genre', string>> = {},
) {
  const res = await request.post(`${API_URL}/movies`, {
    headers: { Authorization: `Bearer ${user.token}` },
    data: { title: 'Matrix', overview: 'Ficção científica', homepage: '', imgUrl: '', genre: 'action', ...movie },
  });
  expect(res.status(), await res.text()).toBe(201);
  return res.json();
}

/**
 * Abre a aplicação já autenticada, gravando no localStorage o mesmo que o
 * formulário de login grava. Usado nos fluxos em que o login não é o foco.
 */
export async function openAuthenticated(page: Page, user: TestUser, path: string) {
  await page.goto('/');
  await page.evaluate(({ email, token }) => {
    localStorage.setItem('user', email);
    localStorage.setItem('accessToken', token);
    localStorage.setItem('accessTokenExpiration', String(Date.now() + 2 * 60 * 60 * 1000));
  }, user);
  await page.goto(path);
}

/** Lista de "My Movies": cada filme é um link com o título. */
export function movieInList(page: Page, title: string) {
  return page.locator('.movies-list-container a').filter({ hasText: title });
}

/** O menu do usuário (e-mail + "Log Out") só aparece ao passar o mouse sobre a inicial. */
export async function openUserMenu(page: Page) {
  await page.locator('.user-nav .user-initial').hover();
  return page.locator('.user-detail');
}
