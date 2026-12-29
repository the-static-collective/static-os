import runpy,subprocess,sys
try:runpy.run_path('/seed/scripts/carpstem-differentiate.py',run_name='__main__')
except subprocess.CalledProcessError as e:
 print('COMPILER_OR_TOOL_STDERR:', e.stderr.decode(errors='replace') if e.stderr else None,flush=True)
 print('COMPILER_OR_TOOL_STDOUT:', e.stdout.decode(errors='replace') if e.stdout else None,flush=True)
 raise
