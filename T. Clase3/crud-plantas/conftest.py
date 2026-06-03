"""Configuracion de PyTest.

La presencia de este conftest.py en la raiz de ``crud-plantas`` hace que PyTest
agregue este directorio a ``sys.path``, de modo que las pruebas puedan importar
``crud_plantas``, ``security`` y ``config`` directamente.
"""
