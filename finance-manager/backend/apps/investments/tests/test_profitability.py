from datetime import date
from decimal import Decimal as D

from django.test import SimpleTestCase

from apps.investments.services.profitability import (
    Movement, Position, simple_return, time_weighted_return, xirr,
)


def day(number):
    return date(2026, 1, number)


def position(value, number, quantity=None):
    return Position(D(value), day(number), None if quantity is None else D(quantity))


class SimpleReturnTests(SimpleTestCase):
    def test_gain_and_loss(self):
        self.assertEqual(simple_return(D("1100"), D("1000")).value, D("10"))
        self.assertEqual(simple_return(D("900"), D("1000")).value, D("-10"))
        self.assertEqual(simple_return(D("0"), D("1000")).value, D("-100"))

    def test_zero_negative_or_missing_capital_is_unavailable(self):
        self.assertEqual(simple_return(D("10"), D("0")).reason, "non_positive_capital")
        self.assertEqual(simple_return(D("10"), D("-5")).reason, "non_positive_capital")
        self.assertEqual(simple_return(None, D("5")).reason, "insufficient_data")


class TimeWeightedReturnTests(SimpleTestCase):
    def test_contribution_does_not_affect_performance(self):
        # +10%, aporte de 1000 no fechamento, +10% => 21%.
        points = [(day(1), {1: position(1000, 1)}), (day(2), {1: position(2100, 2)}), (day(3), {1: position(2310, 3)})]
        result = time_weighted_return(points, {1: [Movement(day(2), D("1000"))]})
        self.assertEqual(result.value, D("21"))
        self.assertEqual([value for _, value in result.series], [D("0"), D("10"), D("21")])

    def test_multiple_contributions_and_withdrawals(self):
        # +10% e aporte 900; -5% e retirada 400; +20%.
        points = [
            (day(1), {1: position(1000, 1)}), (day(2), {1: position(2000, 2)}),
            (day(3), {1: position(1500, 3)}), (day(4), {1: position(1800, 4)}),
        ]
        flows = {1: [Movement(day(2), D("900")), Movement(day(3), D("-400"))]}
        self.assertEqual(time_weighted_return(points, flows).value, D("25.4"))

    def test_full_withdrawal_and_reentry(self):
        points = [
            (day(1), {1: position(100, 1)}), (day(2), {1: position(0, 1)}),
            (day(3), {1: position(500, 3)}), (day(4), {1: position(550, 4)}),
        ]
        flows = {1: [Movement(day(2), D("-110")), Movement(day(3), D("500"))]}
        self.assertEqual(time_weighted_return(points, flows).value, D("21"))

    def test_swap_between_assets_is_neutral(self):
        points = [
            (day(1), {1: position(1000, 1), 2: position(1000, 1)}),
            (day(2), {1: position(0, 2), 2: position(2000, 2)}),
        ]
        flows = {1: [Movement(day(2), D("-1000"))], 2: [Movement(day(2), D("1000"))]}
        self.assertEqual(time_weighted_return(points, flows).value, D("0"))

    def test_cash_income_is_part_of_the_return(self):
        points = [(day(1), {1: position(1000, 1)}), (day(2), {1: position(990, 2)})]
        self.assertEqual(time_weighted_return(points, {}, {1: [Movement(day(2), D("20"))]}).value, D("1"))

    def test_flow_without_same_day_valuation_is_unavailable(self):
        points = [(day(1), {1: position(1000, 1)}), (day(5), {1: position(2100, 5)})]
        result = time_weighted_return(points, {1: [Movement(day(3), D("1000"))]})
        self.assertIsNone(result.value)
        self.assertEqual(result.reason, "missing_valuation_at_flow")

    def test_flow_not_yet_reflected_in_balance_waits_for_next_valuation(self):
        # O snapshot do dia 2 ainda traz o saldo do dia 1: o aporte só conta no seguinte.
        points = [(day(1), {1: position(1000, 1)}), (day(2), {1: position(1000, 1)}), (day(3), {1: position(2100, 2)})]
        self.assertEqual(time_weighted_return(points, {1: [Movement(day(2), D("1000"))]}).value, D("10"))

    def test_unexplained_changes_are_unavailable(self):
        doubled = [(day(1), {1: position(100, 1, 10)}), (day(2), {1: position(200, 2, 20)})]
        self.assertEqual(time_weighted_return(doubled).reason, "unexplained_position_change")
        vanished = [(day(1), {1: position(100, 1)}), (day(2), {1: position(0, 2)})]
        self.assertEqual(time_weighted_return(vanished).reason, "unexplained_position_change")

    def test_missing_amount_and_missing_snapshots(self):
        points = [(day(1), {1: position(100, 1)}), (day(2), {1: position(200, 2)})]
        self.assertEqual(time_weighted_return(points, {1: [Movement(day(2), None)]}).reason, "missing_amount")
        self.assertEqual(time_weighted_return([]).reason, "insufficient_snapshots")
        self.assertEqual(time_weighted_return(points[:1]).reason, "insufficient_snapshots")

    def test_zero_portfolio(self):
        points = [(day(1), {1: position(0, 1)}), (day(2), {1: position(0, 2)})]
        self.assertEqual(time_weighted_return(points).reason, "insufficient_data")


class XirrTests(SimpleTestCase):
    def test_one_year(self):
        self.assertEqual(xirr([(date(2025, 1, 1), D("-1000")), (date(2026, 1, 1), D("1100"))]).value, D("10"))

    def test_irregular_dates_match_reference_value(self):
        # Exemplo publicado na documentação da função XIRR do Excel: 37,3362535%.
        flows = [
            (date(2008, 1, 1), D("-10000")), (date(2008, 3, 1), D("2750")), (date(2008, 10, 30), D("4250")),
            (date(2009, 2, 15), D("3250")), (date(2009, 4, 1), D("2750")),
        ]
        self.assertAlmostEqual(xirr(flows).value, D("37.3363"), places=3)

    def test_negative_return_and_long_period(self):
        self.assertEqual(xirr([(date(2025, 1, 1), D("-1000")), (date(2026, 1, 1), D("500"))]).value, D("-50"))
        self.assertTrue(xirr([(date(1980, 1, 1), D("-1")), (date(2026, 1, 1), D("1000"))]).available)

    def test_insufficient_or_invalid_flows(self):
        self.assertEqual(xirr([]).reason, "insufficient_flows")
        self.assertEqual(xirr([(day(1), D("-10")), (day(1), D("11"))]).reason, "insufficient_flows")
        self.assertEqual(xirr([(day(1), D("-10")), (day(2), D("-11"))]).reason, "no_sign_change")

    def test_multiple_solutions_are_not_guessed(self):
        flows = [(date(2023, 1, 1), D("-100")), (date(2024, 1, 1), D("230")), (date(2024, 12, 31), D("-132"))]
        self.assertEqual(xirr(flows).reason, "multiple_solutions")

    def test_rate_outside_search_range_does_not_converge(self):
        self.assertEqual(xirr([(day(1), D("-1")), (day(2), D("1000"))]).reason, "no_convergence")
