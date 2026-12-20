import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from service import login, RemoteError


class LoginTests(unittest.IsolatedAsyncioTestCase):
    def manager(self):
        manager = MagicMock()
        pw = MagicMock()
        manager.__aenter__ = AsyncMock(return_value=pw)
        manager.__aexit__ = AsyncMock(return_value=False)
        return manager, pw

    async def test_driver_error_is_actionable(self):
        manager, pw = self.manager()
        manager.__aenter__.side_effect = FileNotFoundError('node.exe missing')
        with patch('service.async_playwright', return_value=manager):
            with self.assertRaisesRegex(RemoteError, 'browser integration.*FileNotFoundError'):
                await login(MagicMock(), MagicMock())

    async def test_browser_failures_not_hidden(self):
        manager, pw = self.manager()
        pw.chromium.launch = AsyncMock(side_effect=RuntimeError('Executable does not exist'))
        with patch('service.async_playwright', return_value=manager):
            with self.assertRaisesRegex(RemoteError, 'Chrome or Edge.*Executable does not exist'):
                await login(MagicMock(), MagicMock())
        self.assertEqual(pw.chromium.launch.await_count, 2)

    async def test_navigation_error_is_specific_and_redacted(self):
        manager, pw = self.manager()
        browser, context, page = AsyncMock(), AsyncMock(), AsyncMock()
        pw.chromium.launch = AsyncMock(return_value=browser)
        browser.new_context.return_value = context
        context.new_page.return_value = page
        page.goto.side_effect = RuntimeError('https://accounts.lidl.com/?token=PRIVATE')
        with patch('service.async_playwright', return_value=manager):
            with self.assertRaises(RemoteError) as error:
                await login(MagicMock(), MagicMock())
        self.assertIn('sign-in page', str(error.exception))
        self.assertNotIn('PRIVATE', str(error.exception))
        browser.close.assert_awaited_once()

    async def test_window_error_survives_close_error(self):
        manager, pw = self.manager()
        browser = AsyncMock()
        pw.chromium.launch = AsyncMock(return_value=browser)
        browser.new_context.side_effect = RuntimeError('context failed')
        browser.close.side_effect = RuntimeError('cleanup failed')
        with patch('service.async_playwright', return_value=manager):
            with self.assertRaisesRegex(RemoteError, 'sign-in window.*context failed'):
                await login(MagicMock(), MagicMock())
