import unittest

from state import StateStore


class AlertExpiryTests(unittest.TestCase):
    def test_expiry_is_independent_and_reactivation_restarts_timer(self):
        store = StateStore("10:00")
        store.update(bread_alert=True, bread_alert_changed_at=100,
                     snake_alert=True, snake_alert_changed_at=200)
        store.expire_alerts(1899)
        self.assertTrue(store.get().bread_alert)
        store.expire_alerts(1900)
        self.assertFalse(store.get().bread_alert)
        self.assertTrue(store.get().snake_alert)
        store.update(snake_alert=True, snake_alert_changed_at=1950)
        store.expire_alerts(2000)
        self.assertTrue(store.get().snake_alert)
        store.expire_alerts(3750)
        self.assertFalse(store.get().snake_alert)

    def test_disabled_alert_is_not_modified(self):
        store = StateStore("10:00")
        store.update(bread_alert=False, bread_alert_changed_at=100)
        store.expire_alerts(5000)
        self.assertEqual(store.get().bread_alert_changed_at, 100)


if __name__ == "__main__":
    unittest.main()
