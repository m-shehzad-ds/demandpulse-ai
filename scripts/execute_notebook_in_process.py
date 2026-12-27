"""Local IPython fallback for sandboxes without Jupyter kernel sockets."""
from pathlib import Path
import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
p=Path("notebooks/forecast_walkthrough.ipynb")
nb=nbformat.read(p,as_version=4)
shell=InteractiveShell.instance()
count=0
for cell in nb.cells:
    if cell.cell_type!="code":continue
    count+=1
    with capture_output(stdout=True,stderr=True,display=True) as captured:
        result=shell.run_cell(cell.source,store_history=True)
    if not result.success:
        raise RuntimeError(result.error_before_exec or result.error_in_exec)
    outputs=[]
    if captured.stdout:
        outputs.append(nbformat.v4.new_output("stream",name="stdout",text=captured.stdout))
    if captured.stderr:
        outputs.append(nbformat.v4.new_output("stream",name="stderr",text=captured.stderr))
    for display in captured.outputs:
        outputs.append(nbformat.v4.new_output("display_data",data=display.data,metadata=display.metadata))
    # Captured stdout includes any plain interactive output from run_cell.
    cell.execution_count=count
    cell.outputs=outputs
nb.metadata["demandpulse_execution"]={"method":"Python 3.12 IPython InteractiveShell; fresh process in-process",
    "reason":"Cloud Jupyter TCP and IPC kernel sockets not permitted","code_cells":count,"errors":0}
nbformat.write(nb,p)
print(f"PASS: {count} notebook code cells executed in order via fresh-process in-process IPython; zero errors.")
