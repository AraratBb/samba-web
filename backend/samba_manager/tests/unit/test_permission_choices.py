from django.test import TestCase

from samba_manager.models import SambaShare


class TestPermissionChoices(TestCase):
    """Test the Permission choices in the SambaShare model."""

    def test_permission_choices(self):
        """Test that the Permission choices are correctly defined."""
        # Check that the Permission class exists
        assert hasattr(SambaShare, "Permission")

        # Check that the Permission class has the correct attributes
        assert hasattr(SambaShare.Permission, "READ_ONLY")
        assert hasattr(SambaShare.Permission, "READ_WRITE")
        assert hasattr(SambaShare.Permission, "FULL_ACCESS")

        # Check that the Permission values are correct
        assert SambaShare.Permission.READ_ONLY == "RO"
        assert SambaShare.Permission.READ_WRITE == "RW"
        assert SambaShare.Permission.FULL_ACCESS == "FA"

        # Check that the Permission labels are correct
        assert SambaShare.Permission.READ_ONLY.label == "Read Only"
        assert SambaShare.Permission.READ_WRITE.label == "Read Write"
        assert SambaShare.Permission.FULL_ACCESS.label == "Full Access"

        # Check that the Permission choices are correct
        choices = SambaShare.Permission.choices
        assert ("RO", "Read Only") in choices
        assert ("RW", "Read Write") in choices
        assert ("FA", "Full Access") in choices

    def test_permission_in_model(self):
        """Test that the Permission choices are correctly used in the model."""
        # Create a share with each permission type
        share_ro = SambaShare(path="/tmp/test_ro", name="test_ro", default_permission=SambaShare.Permission.READ_ONLY)
        share_rw = SambaShare(path="/tmp/test_rw", name="test_rw", default_permission=SambaShare.Permission.READ_WRITE)
        share_fa = SambaShare(path="/tmp/test_fa", name="test_fa", default_permission=SambaShare.Permission.FULL_ACCESS)

        # Check that the permission values are correct
        assert share_ro.default_permission == "RO"
        assert share_rw.default_permission == "RW"
        assert share_fa.default_permission == "FA"

        # Check that the get_default_permission_display method returns the correct labels
        assert share_ro.get_default_permission_display() == "Read Only"
        assert share_rw.get_default_permission_display() == "Read Write"
        assert share_fa.get_default_permission_display() == "Full Access"
