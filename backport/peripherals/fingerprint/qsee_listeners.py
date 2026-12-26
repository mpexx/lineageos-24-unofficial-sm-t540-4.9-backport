"""Listener symbols referenced by CWJ1 qseecomd."""
listeners = {
    'libdrmfs.so': ('fs_start', 'gpfs_start'),
    'libdrmtime.so': ('atime_start',),
    'libssd.so': ('ssd_start',),
    'libsecureui.so': ('secure_ui_start',),
    'libops.so': ('ops_start',),
    'librpmb.so': ('rpmb_start',),
    'libGPreqcancel.so': ('gp_reqcancel_start',),
    'libqisl.so': ('qisl_start',),
}
