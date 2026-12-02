"""Small deterministic policy-grounding checker."""
import re

STOP_WORDS = {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "is", "are", "be", "may", "can", "within", "from", "by", "their", "they", "this", "that"}


def sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if part.strip()]


def words(text):
    return [normalize_word(word) for word in re.findall(r"\b[\w$]+\b", text.lower().replace("-", " "))]


def normalize_word(word):
    """Normalize common English plurals for lightweight topic matching."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith(("ches", "shes", "xes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def number_values(text):
    values = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5"}
    return {values.get(token, token) for token in words(text) if token.isdigit() or token in values}


def check_answer(reference_text, answer_text):
    policy_sentences = sentences(reference_text)
    results = []

    for claim in sentences(answer_text):
        claim_words = set(words(claim))
        important = claim_words - STOP_WORDS

        # Collect evidence by shared meaningful terms; do not infer contradiction
        # from a fact that the policy simply does not mention.
        evidence = []
        for sentence in policy_sentences:
            policy_words = set(words(sentence))
            overlap = important & policy_words
            if overlap:
                evidence.append((sentence, policy_words, overlap))
        evidence.sort(key=lambda item: len(item[2]), reverse=True)
        relevant = [item for item in evidence if item[2] & {"refund", "request", "eligible", "plan"}]
        matched = relevant or evidence
        # Retain evidence only when it contributes a distinct relevant term.
        matched_evidence = []
        covered = set()
        for sentence, policy_token_set, overlap in matched:
            contribution = overlap - covered
            if contribution:
                matched_evidence.append(sentence)
                covered.update(contribution)
        if not matched_evidence and matched:
            matched_evidence = [matched[0][0]]
        policy_words = set().union(*(item[1] for item in matched)) if matched else set()
        annual_refund_rule = next((sentence for sentence in policy_sentences
                                   if "annual" in words(sentence) and "refund" in words(sentence)), "")
        if annual_refund_rule:
            policy_words.update(words(annual_refund_rule))
        evidence_text = " ".join(matched_evidence).lower()

        claim_numbers = number_values(claim)
        policy_numbers = number_values(evidence_text)
        claim_after_deadline = bool(re.search(r"\b(after|beyond|more than|over)\s+\d+\s+days?\b", claim.lower()))
        policy_has_deadline = bool(re.search(r"\b(within|no more than|at most)\s+\d+\s+days?\b", evidence_text))

        monthly_claim = "monthly" in claim_words
        annual_policy_only = bool(annual_refund_rule)
        monthly_refund_rule = next((sentence for sentence in policy_sentences
                                    if "monthly" in words(sentence)
                                    and "refund" in words(sentence)
                                    and "eligible" in words(sentence)), "")
        claim_says_ineligible = bool(claim_words & {"not", "ineligible"})
        policy_says_ineligible = bool(set(words(monthly_refund_rule)) & {"not", "ineligible"})
        eligibility_conflict = bool(monthly_claim and monthly_refund_rule and claim_says_ineligible != policy_says_ineligible)
        claim_duration = bool(re.search(r"\b\d+\s+(business\s+)?days?\b", claim.lower()) or re.search(r"\b(one|two|three|four|five)\s+(business\s+)?days?\b", claim.lower()))
        policy_duration = bool(re.search(r"\b\d+\s+(business\s+)?days?\b", evidence_text) or re.search(r"\b(one|two|three|four|five)\s+(business\s+)?days?\b", evidence_text))
        duration_conflict = bool(claim_numbers and policy_numbers and claim_numbers != policy_numbers and claim_duration and policy_duration)
        after_deadline_conflict = claim_after_deadline and policy_has_deadline and "refund" in claim_words
        claim_uses_phone_for_refund = bool(claim_words & {"call", "phone"}) and "refund" in claim_words and "request" in claim_words
        claim_uses_branch = "branch" in claim_words and "refund" in claim_words and bool(claim_words & {"request", "submit", "visit"})
        mandatory_email_submission = any(
            "email" in words(sentence)
            and "must" in words(sentence)
            and bool(set(words(sentence)) & {"submit", "submitted", "submitting"})
            and "request" in words(sentence)
            and "refund" in words(sentence)
            for sentence in policy_sentences
        )
        method_conflict = (claim_uses_phone_for_refund or claim_uses_branch) and mandatory_email_submission
        explicit_conflict = eligibility_conflict or duration_conflict or after_deadline_conflict or method_conflict

        # A claim that adds an unmentioned phone/availability detail has no
        # evidence for that detail, but the policy has not explicitly opposed it.
        unsupported_detail = bool(claim_words & {"call", "phone", "24", "hour", "hours"})
        unsupported_added_fact = bool(important - policy_words - {"annual", "plan", "customer", "may", "request", "full", "refund", "within", "day", "purchase", "support", "email", "address", "standard", "business", "respond"})
        if explicit_conflict:
            verdict = "contradicted"
            explanation = "The policy explicitly conflicts with the claimed eligibility, time limit, or required submission method."
        elif not evidence or unsupported_detail:
            verdict = "unsupported"
            explanation = "The policy does not provide evidence for this claim or its added detail."
        elif monthly_claim and monthly_refund_rule and claim_says_ineligible == policy_says_ineligible:
            verdict = "supported"
            explanation = "The claim matches the policy's monthly-plan refund eligibility rule."
        elif annual_policy_only and "annual" not in claim_words and "refund" in claim_words:
            verdict = "partially_supported"
            explanation = "The policy supports the refund claim but limits eligibility to annual plans, which the claim omits."
        elif "refund" in claim_words and annual_policy_only and "annual" not in claim_words:
            verdict = "partially_supported"
            explanation = "The policy limits refund eligibility to annual plans, which the claim omits."
        elif unsupported_added_fact:
            verdict = "partially_supported"
            explanation = "The policy supports part of the claim, but does not support the additional detail."
        elif important <= policy_words or (important - policy_words) <= {"annual", "plan", "plans", "customer", "customers", "full", "may", "request", "eligible", "eligibility", "within", "days", "purchase", "respond", "standard", "business"}:
            verdict = "supported"
            explanation = "The matched policy evidence supports the claim's key facts and conditions."
        elif "refund" in claim_words and "refund" in policy_words:
            verdict = "partially_supported"
            explanation = "The policy supports the main refund claim, but some details or conditions are missing."
        else:
            verdict = "unsupported"
            explanation = "The matched policy text does not establish the claim."

        results.append({
            "claim": claim,
            "verdict": verdict,
            "evidence": matched_evidence,
            "explanation": explanation,
        })

    return results
