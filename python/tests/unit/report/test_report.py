"""Tests for the ReportGenerator."""

import pytest

from quantrix.report.generator import (
    ReportGenerator,
    ReportSection,
    section_from_interpretation,
)


class TestReportGenerator:
    @pytest.fixture
    def generator(self):
        return ReportGenerator()

    def test_empty_report(self, generator):
        report = generator.create_report("Test Report")
        md = generator.render_markdown(report)
        assert "# Test Report" in md

    def test_report_with_sections(self, generator):
        sections = [
            ReportSection(
                heading="Descriptive Statistics",
                interpretation="The average income was 45,200 (SD = 12,500).",
            ),
            ReportSection(
                heading="t-test",
                subheading="Income by Gender",
                interpretation="Males earned significantly more than females, t(1245) = 3.42, p < .001.",
                safety_notes=["Sample sizes were unequal across groups."],
            ),
        ]
        report = generator.create_report(
            "Income Analysis",
            dataset_info={
                "name": "CGSS2021",
                "n_rows": 1247,
                "n_columns": 5,
                "source_format": "sav",
            },
            sections=sections,
        )
        md = generator.render_markdown(report)
        assert "# Income Analysis" in md
        assert "CGSS2021" in md
        assert "1247" in md
        assert "Descriptive Statistics" in md
        assert "t-test" in md
        assert "significantly" in md
        assert "Sample sizes" in md

    def test_table_rendering(self, generator):
        section = ReportSection(
            heading="Group Descriptives",
            interpretation="",
            tables=[
                {
                    "title": "Table 1. Group Means",
                    "columns": ["Group", "N", "Mean", "SD"],
                    "rows": [
                        ["Male", 600, 49200, 12000],
                        ["Female", 647, 41000, 10500],
                    ],
                }
            ],
        )
        report = generator.create_report("Test", sections=[section])
        md = generator.render_markdown(report)
        assert "Table 1" in md
        assert "Male" in md
        assert "49200" in md

    def test_section_factory(self):
        section = section_from_interpretation(
            heading="Test",
            interpretation="Significant result.",
            safety_notes=["Small sample."],
        )
        assert section.heading == "Test"
        assert section.interpretation == "Significant result."
        assert section.safety_notes == ["Small sample."]

    def test_html_output(self, generator):
        report = generator.create_report(
            "HTML Test",
            sections=[ReportSection(heading="Results", interpretation="p < .05")],
        )
        html = generator.render_html(report)
        assert "<h1>HTML Test</h1>" in html
        assert "<h3>Results</h3>" in html
        assert "p &lt; .05" in html
        assert "p < .05" not in html


class TestReportAPI:
    """Integration tests for the server-side report generation API."""

    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient

        from quantrix.server.app import app

        return TestClient(app)

    @pytest.fixture
    def dataset_id(self, client):
        csv = (
            b"score,group\n"
            b"1,A\n2,A\n3,A\n4,A\n"
            b"5,B\n6,B\n7,B\n8,B\n"
        )
        r = client.post(
            "/api/data/import",
            files={"file": ("report.csv", csv, "text/csv")},
        )
        assert r.status_code == 200
        return r.json()["dataset_id"]

    def test_generate_report_from_server_analysis(self, client, dataset_id):
        r = client.post(
            "/api/report/generate",
            json={
                "title": "API Test Report",
                "dataset_id": dataset_id,
                "method_name": "independent_ttest",
                "dependent": "score",
                "independents": ["group"],
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["title"] == "API Test Report"
        assert data["format"] == "apa"
        assert "## Results" in data["markdown"]
        assert "independent_ttest" in data["markdown"]
        assert len(data["html"]) > 0
        assert data["section_count"] == 1

    def test_report_rejects_client_supplied_sections(self, client):
        r = client.post(
            "/api/report/generate",
            json={
                "title": "Forged Report",
                "sections": [
                    {"heading": "A", "interpretation": "Fabricated result."}
                ],
            },
        )
        assert r.status_code == 422

    def test_report_unknown_dataset_returns_404(self, client):
        r = client.post(
            "/api/report/generate",
            json={
                "dataset_id": "999",
                "method_name": "descriptives",
                "dependent": "x",
            },
        )
        assert r.status_code == 404
