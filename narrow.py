"""Restrict the tool descriptions Claude receives. The hooks still enforce each action."""
PREFIX = 'mcp__claude-in-chrome__'
READ = ('tabs_context_mcp','tabs_create_mcp','navigate','get_page_text')
EDIT = READ + ('read_page','computer','form_input')
CATALOG = EDIT + ('javascript_tool','find','browser_batch','resize_window',
                  'gif_creator','upload_image','tabs_close_mcp','read_console_messages',
                  'read_network_requests','file_upload','switch_browser',
                  'list_connected_browsers','select_browser')

def options(edit=False):
    selected = EDIT if edit else READ
    allowed = ','.join(PREFIX+t for t in selected)
    denied = ','.join(PREFIX+t for t in CATALOG if t not in selected)
    return ['--tools',allowed,'--allowedTools',allowed,'--disallowedTools',denied]
