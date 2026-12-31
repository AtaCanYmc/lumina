from pathlib import Path
import unittest


def workflow_text(name: str) -> str:
    return (Path(__file__).parents[1] / ".github" / "workflows" / name).read_text(encoding="utf-8")


class AutoMergeWorkflowTests(unittest.TestCase):
    def test_owner_condition_is_explicit_and_does_not_use_unary_bang(self):
        text = workflow_text("owner-auto-merge.yml")
        self.assertIn("if: ${{ github.event.pull_request.user.login == github.repository_owner && github.event.pull_request.draft == false }}", text)
        self.assertNotIn("!github.event.pull_request.draft", text)

    def test_dependabot_conditions_are_explicit(self):
        text = workflow_text("dependabot-auto-merge.yml")
        self.assertIn("if: ${{ github.event.pull_request.user.login == 'dependabot[bot]' }}", text)
        self.assertIn("if: ${{ steps.metadata.outputs.update-type != 'version-update:semver-major' }}", text)

    def test_both_workflows_keep_target_permissions_and_merge_commands(self):
        for name in ("owner-auto-merge.yml", "dependabot-auto-merge.yml"):
            text = workflow_text(name)
            self.assertIn("pull_request_target:", text)
            self.assertIn("contents: write", text)
            self.assertIn("pull-requests: write", text)
            self.assertIn('gh pr review --approve "$PR_URL"', text)
            self.assertIn('gh pr merge --auto --squash "$PR_URL"', text)


if __name__ == "__main__":
    unittest.main()
