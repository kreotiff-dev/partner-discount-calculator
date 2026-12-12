import unittest

from practice_data import validate_partner


class PartnerValidationTests(unittest.TestCase):
    def setUp(self):
        self.fields = {
            "name": "  Север  ", "partner_type": "ООО", "rating": "8",
            "address": "", "director": "", "phone": "", "email": " office@example.test ",
            "inn": "771234567890",
        }

    def test_trims_fields_and_returns_integer_rating(self):
        result = validate_partner(self.fields)
        self.assertEqual(result.name, "Север")
        self.assertEqual(result.email, "office@example.test")
        self.assertEqual(result.rating, 8)

    def test_requires_mandatory_fields_and_valid_format(self):
        for field, value in (("name", " "), ("email", ""), ("email", "wrong"), ("inn", "bad"), ("partner_type", "other")):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    validate_partner({**self.fields, field: value})

    def test_rejects_invalid_rating(self):
        for rating in ("-1", "1.5", "1_0", "", "abc"):
            with self.subTest(rating=rating):
                with self.assertRaisesRegex(ValueError, "Рейтинг"):
                    validate_partner({**self.fields, "rating": rating})


if __name__ == "__main__":
    unittest.main()
