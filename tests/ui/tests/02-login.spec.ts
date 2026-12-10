import { test, expect } from '@playwright/test';
import { createUser, openUserMenu, uniqueEmail, PASSWORD } from './helpers';

// Fluxo crítico 2 — Login (RF02), tabela de decisão e-mail x senha
test.describe('Login (RF02)', () => {
  test('UI-06 [CT06] credenciais válidas autenticam e mostram o usuário no cabeçalho', async ({ page, request }) => {
    const user = await createUser(request);

    await page.goto('/signin');
    await page.getByPlaceholder('Email address').fill(user.email);
    await page.getByPlaceholder('Password').fill(user.password);
    await page.getByRole('button', { name: 'Sign In' }).click();

    await expect(page).toHaveURL(/\/$/);
    const menu = await openUserMenu(page);
    await expect(menu).toContainText(user.email);
    await expect(page.getByRole('button', { name: 'Log Out' })).toBeVisible();
    expect(await page.evaluate(() => localStorage.getItem('accessToken'))).toBeTruthy();
  });

  test('UI-07 [CT07] senha incorreta mostra erro 403 e não autentica', async ({ page, request }) => {
    const user = await createUser(request);

    await page.goto('/signin');
    await page.getByPlaceholder('Email address').fill(user.email);
    await page.getByPlaceholder('Password').fill('senhaErrada');
    await page.getByRole('button', { name: 'Sign In' }).click();

    await expect(page.getByText('Credentials incorrect')).toBeVisible();
    await expect(page.getByText('Status - 403')).toBeVisible();
    await expect(page).toHaveURL(/\/signin$/);
    expect(await page.evaluate(() => localStorage.getItem('accessToken'))).toBeNull();
  });

  test('UI-08 [CT08] usuário inexistente mostra erro 403', async ({ page }) => {
    await page.goto('/signin');
    await page.getByPlaceholder('Email address').fill(uniqueEmail('naoexiste'));
    await page.getByPlaceholder('Password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign In' }).click();

    await expect(page.getByText('Credentials incorrect')).toBeVisible();
    await expect(page.getByText('Status - 403')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Log In' })).toBeVisible();
  });

  test('UI-09 [CT09] campos vazios mostram erro 400', async ({ page }) => {
    await page.goto('/signin');
    await page.getByRole('button', { name: 'Sign In' }).click();

    await expect(page.getByText('Status - 400')).toBeVisible();
    await expect(page.getByText('email should not be empty')).toBeVisible();
    await expect(page.getByText('password should not be empty')).toBeVisible();
  });
});
