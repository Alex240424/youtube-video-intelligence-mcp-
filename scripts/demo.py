"""Offline canonical MCP demonstration. Approval is simulated only with fixtures."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from yt_mcp.server import MCPServer
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.config import get_config
from yt_mcp.config import config


def main():
    # Tiny fixture library: lower the sample threshold ONLY for this demo.
    cfg = get_config()
    config._GLOBAL_CONFIG = cfg.model_copy(update={'recommend': cfg.recommend.model_copy(update={'min_items': 3})})
    server = MCPServer(provider=RecordedProvider())
    approved = False
    server.registry.approval = lambda proposal: approved
    def call(name, args, expect=True):
        result = server.handle_jsonrpc({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':name,'arguments':args}})
        data = json.loads(result['result']['content'][0]['text'])
        assert data['ok'] == expect, data
        print(name, json.dumps(data, indent=2))
        return data.get('data')
    call('find_similar_videos', {'video':'synth_vid01'})
    call('find_similar_channels', {'channel':'@syntheticedu'})
    call('recommend_videos', {})
    call('analyze_engagement', {'scope':'all'})
    p = call('plan_playlist', {'topic':'quantum','total_duration_seconds':1800,'max_video_seconds':1200})
    args = {'proposal_id':p['proposal_id'],'confirmation_token':p['content_hash']}
    call('create_playlist',args,False)
    print('Simulating independent human approval in fixture mode ONLY')
    approved = True
    call('create_playlist',args)
    call('analyze_playlist',{'proposal_id':p['proposal_id']})
    call('get_quota_status',{})
    print('Canonical offline demonstration passed; no live API calls.')

if __name__ == '__main__':
    main()
