"""Synthetic layout fixtures for host-side boundary checks, never camera addresses."""
import unittest
from release import tree

class LayoutTest(unittest.TestCase):
    def facts(self):
        return dict(memory_survey="test fixture",reserved=[],placement={},
                    mpidr_affinity=[0,1],smp_sram_base=0x1000,smp_evidence="fixture")

    def test_three_profiles(self):
        for profile,count,mem in (("single",1,0x17000000),("smp",2,0x17000000),("full",2,0x80000000)):
            text,_=tree(profile,self.facts(),{})
            self.assertEqual(text.count('device_type = "cpu"')+text.count('device_type="cpu"'),count)
            self.assertIn(hex(mem),text)

    def test_exclusive_end_at_4g(self):
        f=self.facts()
        f["reserved"]=[dict(base=0xfffff000,size=4096,owner="fixture",evidence="fixture")]
        _,ranges=tree("full",f,{})
        self.assertEqual(ranges[0][2],1<<32)
        f["reserved"][0]["size"]+=1
        with self.assertRaisesRegex(ValueError,"outside"):tree("full",f,{})

    def test_image_bss_overlaps_initrd(self):
        f=self.facts()
        f["placement"]={"kernel":0xe0100000,"initramfs":0xe0110000}
        with self.assertRaisesRegex(ValueError,"overlaps"):
            tree("single",f,{"kernel":0x18000,"initramfs":0x8000})

    def test_soak_requires_full_profile_and_card(self):
        f=self.facts()
        f["soak_seconds"]=3600
        with self.assertRaisesRegex(ValueError,"soak"):tree("full",f,{})
        f["logdev"]="/dev/mmcblk0p1"
        text,_=tree("full",f,{})
        self.assertIn("z50.soakseconds=3600",text)

    def test_missing_evidence_and_bad_affinity(self):
        f=self.facts()
        f["mpidr_affinity"]=[0,2]
        with self.assertRaisesRegex(ValueError,"affinity"):tree("smp",f,{})
        f["memory_survey"]=""
        with self.assertRaisesRegex(ValueError,"survey"):tree("full",f,{})

if __name__=="__main__":
    unittest.main()
