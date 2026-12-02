import unittest
from checker import check_answer
from examples import POLICY, EXAMPLES


class CheckerTests(unittest.TestCase):
    def test_authored_examples(self):
        for name, answer, expected in EXAMPLES:
            with self.subTest(name=name):
                self.assertEqual(check_answer(POLICY, answer)[0]["verdict"], expected)

    def test_contradictions(self):
        self.assertEqual(check_answer(POLICY, "Monthly plans are eligible for refunds.")[0]["verdict"], "contradicted")
        self.assertEqual(check_answer(POLICY, "Annual plan customers may request a refund within 60 days.")[0]["verdict"], "contradicted")

    def test_monthly_plan_ineligibility_matches_policy(self):
        policy = "Monthly plans are not eligible for refunds."
        claim = "Monthly plans are not eligible for refunds."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "supported")

    def test_monthly_plan_eligibility_opposes_policy(self):
        policy = "Monthly plans are not eligible for refunds."
        claim = "Monthly plans are eligible for refunds."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "contradicted")

    def test_unmentioned_phone_support_is_unsupported(self):
        claim = "Customers can call support 24 hours a day to request a refund."
        policy_without_mandatory_method = "Customers on annual plans may request refunds within 30 days. Phone support hours are not specified."
        self.assertEqual(check_answer(policy_without_mandatory_method, claim)[0]["verdict"], "unsupported")

    def test_phone_refund_submission_conflicts_with_mandatory_email(self):
        policy = "Refund requests must be submitted through the support email address."
        claim = "Customers can call support 24 hours a day to request a refund."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "contradicted")

    def test_phone_availability_without_refund_method_is_unsupported(self):
        policy = "Refund requests must be submitted through the support email address."
        claim = "Phone support is available 24/7."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "unsupported")

    def test_missing_annual_eligibility_is_partial(self):
        claim = "Customers can request refunds within 30 days."
        self.assertEqual(check_answer(POLICY, claim)[0]["verdict"], "partially_supported")

    def test_annual_eligibility_claim_is_supported(self):
        claim = "Annual plans are eligible for refunds within 30 days."
        self.assertEqual(check_answer(POLICY, claim)[0]["verdict"], "supported")

    def test_after_deadline_is_contradicted(self):
        claim = "Customers can request a refund after 30 days."
        self.assertEqual(check_answer(POLICY, claim)[0]["verdict"], "contradicted")

    def test_multiple_policy_sentences_can_support_claim(self):
        policy = "Customers may request refunds. Requests must be submitted within 30 days of purchase."
        claim = "Customers may request refunds within 30 days."
        result = check_answer(policy, claim)[0]
        self.assertEqual(result["verdict"], "supported")
        self.assertEqual(len(result["evidence"]), 2)
        self.assertIn("Customers may request refunds", result["evidence"][0])
        self.assertIn("Requests must be submitted within 30 days", result["evidence"][1])

    def test_supported_claim_with_free_shipping_addition_is_partial(self):
        policy = "Customers on annual plans may request a full refund within 30 days."
        claim = "Annual-plan customers may request a full refund within 30 days and receive free shipping."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "partially_supported")

    def test_conflicting_email_response_duration_is_contradicted(self):
        policy = "Standard email support responds within two business days."
        claim = "Standard email support responds within one business day."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "contradicted")

    def test_branch_refund_submission_conflicts_with_mandatory_email(self):
        policy = "Refund requests must be submitted through the support email address."
        claim = "Customers can request refunds by visiting a branch."
        self.assertEqual(check_answer(policy, claim)[0]["verdict"], "contradicted")


if __name__ == "__main__":
    unittest.main()
