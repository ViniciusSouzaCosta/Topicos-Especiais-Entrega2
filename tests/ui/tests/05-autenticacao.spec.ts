import { test, expect } from '@playwright/test';
import { createUser, openAuthenticated, openUserMenu } from './helpers';

// Proteção de rotas e ciclo de sessão (RF07) — transição de estados
test.describe('Sessão e rotas protegidas (RF07)', () => {
  test('UI-22 [CT19] rota protegida sem login redireciona e volta após autenticar', async ({ page, request }) => {
    const user = await createUser(request);

    await page.goto('/movies/list');

    await expect(page).toHaveURL(/\/signin\?message=.*redirectTo=\/movies\/list/);
    await expect(page.getByText('You must login first.')).toBeVisible();

    await page.getByPlaceholder('Email address').fill(user.email);
    await page.getByPlaceholder('Password').fill(user.password);
    await page.getByRole('button', { name: 'Sign In' }).click();

    await expect(page).toHaveURL(/\/movies\/list$/);
    await expect(page.getByRole('heading', { name: 'My Favorite Movies List' })).toBeVisible();
  });

  test('UI-23 [CT19] token expirado é tratado como não autenticado', async ({ page, request }) => {
    const user = await createUser(request);
    await page.goto('/');
    await page.evaluate(({ email, token }) => {
      localStorage.setItem('user', email);
      localStorage.setItem('accessToken', token);
      localStorage.setItem('accessTokenExpiration', String(Date.now() - 1000));
    }, user);

    await page.goto('/movies/list');

    await expect(page).toHaveURL(/\/signin\?message=/);
    expect(await page.evaluate(() => localStorage.getItem('user'))).toBeNull();
  });

  test('UI-24 [CT20] logout encerra a sessão e bloqueia a área protegida', async ({ page, request }) => {
    const user = await createUser(request);
    await openAuthenticated(page, user, '/movies/list');
    await expect(page.getByRole('heading', { name: 'My Favorite Movies List' })).toBeVisible();

    await openUserMenu(page);
    await page.getByRole('button', { name: 'Log Out' }).click();

    await expect(page).toHaveURL(/\/signIn$/i);
    await expect(page.getByRole('link', { name: 'Log In' })).toBeVisible();
    expect(await page.evaluate(() => localStorage.getItem('accessToken'))).toBeNull();

    await page.goto('/movies/list');
    await expect(page).toHaveURL(/\/signin\?message=/);
  });
});
