"""Fresh-process IPython notebook execution for socket-restricted testing."""
from pathlib import Path
import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
p=Path("notebooks/v2_research_walkthrough.ipynb")
nb=nbformat.read(p,as_version=4);shell=InteractiveShell.instance();count=0
for cell in nb.cells:
    if cell.cell_type!="code":continue
    count+=1
    with capture_output(stdout=True,stderr=True,display=True) as captured:
        result=shell.run_cell(cell.source,store_history=True)
    if not result.success:raise RuntimeError(result.error_before_exec or result.error_in_exec)
    outputs=[]
    if captured.stdout:outputs.append(nbformat.v4.new_output("stream",name="stdout",text=captured.stdout))
    if captured.stderr:outputs.append(nbformat.v4.new_output("stream",name="stderr",text=captured.stderr))
    for d in captured.outputs:outputs.append(nbformat.v4.new_output("display_data",data=d.data,metadata=d.metadata))
    cell.execution_count=count;cell.outputs=outputs
nb.metadata["demandpulse_execution"]={"method":"fresh process, in-process IPython", "code_cells":count,"errors":0}
nbformat.write(nb,p)
print(f"PASS: {count} V2 notebook cells executed in fresh-process IPython, zero errors.")
