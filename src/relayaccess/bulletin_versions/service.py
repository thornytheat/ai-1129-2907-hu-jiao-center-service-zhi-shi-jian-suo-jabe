from .timeslice import shelf, provenance, snapshot_digest

def run(case, previous):
    stamp = previous['service_intent']['ticket']['timestamp']
    record, notices = shelf(case['bulletins'],stamp)
    return {
        'summary':'快照按值班时间与发布时刻共同筛选',
        'metrics':{'检索时点':stamp, '历史复盘':'发布后生效'},
        'rows':[{'id':'snapshot','title':'来电时间','detail':'已定位业务历史快照','value':stamp}],
        'snapshot':record,
        'candidate_reasons':dict(notices),
        'source_versions':provenance(record),
        'internal_snapshot_digest':snapshot_digest(record,stamp),
    }
