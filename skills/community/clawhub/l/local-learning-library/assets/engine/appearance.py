"""Shared local appearance resources for every library page."""
from pathlib import Path

def write_assets(root):
 folder=root/'site/_资源'
 for source,target in [('appearance.css','外观.css'),('appearance_client.js','外观.js')]:
  (folder/target).write_text(Path(__file__).with_name(source).read_text())
