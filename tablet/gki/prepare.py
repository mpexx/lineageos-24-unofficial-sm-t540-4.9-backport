"""Use the reference tree's own Kbuild rules for selected drivers only."""
from pathlib import Path
import re
src = Path("work/reference-src/drivers").resolve()
out = Path("work/soc")
groups = {
    "clk/qcom": "COMMON_CLK_QCOM QCOM_CLK_RPMH SDM_GCC_845",
    "soc/qcom": "QCOM_LLCC QCOM_AOSS_QMP QCOM_COMMAND_DB QCOM_RPMH QCOM_SMEM QCOM_INLINE_CRYPTO_ENGINE",
    "pmdomain/qcom": "QCOM_RPMHPD",
    "interconnect/qcom": "INTERCONNECT_QCOM_BCM_VOTER INTERCONNECT_QCOM_RPMH INTERCONNECT_QCOM_SDM670",
    "regulator": "REGULATOR_QCOM_RPMH REGULATOR_QCOM_REFGEN REGULATOR_QCOM_SPMI",
    "spmi": "SPMI_MSM_PMIC_ARB",
    "mfd": "MFD_SPMI_PMIC",
    "pinctrl/qcom": "PINCTRL_MSM PINCTRL_SDM670 PINCTRL_QCOM_SPMI_PMIC",
    "irqchip": "QCOM_PDC",
    "hwspinlock": "HWSPINLOCK_QCOM",
    "power/reset": "REBOOT_MODE POWER_RESET_QCOM_PON",
    "dma/qcom": "QCOM_GPI_DMA",
    "i2c/busses": "I2C_QCOM_GENI I2C_GPIO",
    "i2c": "I2C_CHARDEV",
    "i2c/algos": "I2C_ALGOBIT",
    "nvmem": "NVMEM_QCOM_QFPROM",
    "mmc/host": "MMC_CQHCI MMC_SDHCI_MSM",
    "phy/qualcomm": "PHY_QCOM_QUSB2",
    "iommu/arm/arm-smmu": "ARM_SMMU",
}
flags = "QCOM_SCM " + " ".join(groups.values())
lines = ["subdir-ccflags-y := " + " ".join("-DCONFIG_"+x+"_MODULE=1" for x in flags.split())
         + " -DCONFIG_ARM_SMMU_QCOM=1 -DCONFIG_ARM_SMMU_DISABLE_BYPASS_BY_DEFAULT=1"
         + " -DCONFIG_ARM_SMMU_MMU_500_CPRE_ERRATA=1"]
for group, config in groups.items():
    d = out/group
    d.mkdir(parents=True, exist_ok=True)
    for file in (src/group).iterdir():
        if file.suffix in (".c", ".h") and not (d/file.name).exists():
            (d/file.name).symlink_to(file)
    rules = (src/group/"Makefile").read_text().splitlines()
    keep = []
    for key in config.split():
        match = [r for r in rules if r.startswith("obj-$(CONFIG_"+key+")")]
        assert match, key
        for rule in match:
            name = rule.split()[-1].removesuffix(".o")
            keep.append(rule.replace("$(CONFIG_"+key+")", "m"))
            keep.extend(r.replace("$(CONFIG_ARM_SMMU_QCOM)", "y") for r in rules
                        if re.match(re.escape(name)+r"-(y|objs|\$\()", r))
    if group == "soc/qcom":
        keep.append("ccflags-y := -I$(src)")
    (d/"Kbuild").write_text("\n".join(keep)+"\n")
    lines.append("obj-m += "+group+"/")
(out/"Kbuild").write_text("\n".join(lines)+"\n")
for group in ("pinctrl", "dma", "iommu", "mmc/core"):
    (out/group).mkdir(parents=True, exist_ok=True)
    for file in (src/group).glob("*.h"):
        if not (out/group/file.name).exists():
            (out/group/file.name).symlink_to(file)
