from .scope import trim, ticket_dimensions, evidence_surface

def run(case, previous):
    context = previous['service_intent']
    snapshot = previous['bulletin_versions']['snapshot']
    allowed, denied = trim(snapshot,context['ticket'],context['exclusions'])
    scope = ticket_dimensions(context['ticket'])
    labels = {'market':'服务地区','subscription':'产品方案','channel':'受理渠道','audience':'服务对象'}
    return {
        'summary':'只搜索此客户可使用的已审批服务话术',
        'metrics':{'可检索通告':len(allowed),'核验维度':len(scope)},
        'rows':[{'id':field,'title':labels[field],'detail':'服务适用范围','value':value} for field,value in scope.items()],
        'applicable':allowed,
        'authorization_basis':evidence_surface(allowed,context['ticket']),
        'internal_exclusions':dict(denied),
    }
