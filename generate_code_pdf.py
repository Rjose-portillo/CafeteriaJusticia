"""
Script para generar PDF con todo el código del proyecto.
Incluye todos los archivos Python, documentación y configuración.
"""
import os
from pathlib import Path
from datetime import datetime
from typing import List, Tuple


def get_project_files() -> List[Tuple[str, str]]:
    """
    Obtiene todos los archivos relevantes del proyecto.
    Retorna lista de tuplas (ruta_relativa, ruta_absoluta)
    """
    base_dir = Path("/home/user/webapp")
    files = []
    
    # Extensiones a incluir
    extensions = {
        '.py', '.md', '.txt', '.yml', '.yaml', '.json',
        '.env.example', '.sh', '.toml', '.cfg'
    }
    
    # Directorios a excluir
    exclude_dirs = {
        '__pycache__', '.git', 'venv', 'env', '.pytest_cache',
        'node_modules', '.vscode', '.idea', 'dist', 'build'
    }
    
    for root, dirs, filenames in os.walk(base_dir):
        # Filtrar directorios excluidos
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        for filename in filenames:
            file_path = Path(root) / filename
            
            # Verificar extensión
            if file_path.suffix in extensions or filename in ['.env.example', '.gitignore']:
                relative_path = file_path.relative_to(base_dir)
                files.append((str(relative_path), str(file_path)))
    
    # Ordenar por ruta
    files.sort(key=lambda x: x[0])
    
    return files


def generate_markdown_document() -> str:
    """
    Genera documento Markdown con todo el código.
    """
    output = []
    
    # Header
    output.append("# JUSTICIA Y CAFÉ V2 - CÓDIGO COMPLETO DEL PROYECTO")
    output.append("")
    output.append(f"**Fecha de generación:** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    output.append("")
    output.append("**Versión:** 2.0.0 (100% Funcional)")
    output.append("")
    output.append("---")
    output.append("")
    
    # Tabla de contenidos
    output.append("## 📋 TABLA DE CONTENIDOS")
    output.append("")
    
    files = get_project_files()
    
    # Agrupar por categoría
    categories = {
        "Documentación": [],
        "Configuración": [],
        "Core Backend": [],
        "Modelos": [],
        "Servicios": [],
        "API Endpoints": [],
        "Scripts": [],
        "Frontend": []
    }
    
    for rel_path, abs_path in files:
        if rel_path.endswith('.md'):
            categories["Documentación"].append((rel_path, abs_path))
        elif rel_path.startswith('app/models/'):
            categories["Modelos"].append((rel_path, abs_path))
        elif rel_path.startswith('app/services/'):
            categories["Servicios"].append((rel_path, abs_path))
        elif rel_path.startswith('app/api/'):
            categories["API Endpoints"].append((rel_path, abs_path))
        elif rel_path.startswith('app/core/') or rel_path == 'app/main.py':
            categories["Core Backend"].append((rel_path, abs_path))
        elif rel_path.endswith(('.sh', 'seed_', '.txt', '.example', '.yml')):
            categories["Configuración"].append((rel_path, abs_path))
        elif rel_path.endswith('.py') and not rel_path.startswith('app/'):
            categories["Scripts"].append((rel_path, abs_path))
        elif rel_path.startswith('frontend'):
            categories["Frontend"].append((rel_path, abs_path))
    
    # Generar TOC
    for category, files_list in categories.items():
        if files_list:
            output.append(f"### {category}")
            output.append("")
            for rel_path, _ in files_list:
                anchor = rel_path.replace('/', '-').replace('.', '-')
                output.append(f"- [{rel_path}](#{anchor})")
            output.append("")
    
    output.append("---")
    output.append("")
    output.append("\\pagebreak")
    output.append("")
    
    # Contenido de archivos
    output.append("## 📄 CONTENIDO DE ARCHIVOS")
    output.append("")
    
    for category, files_list in categories.items():
        if not files_list:
            continue
        
        output.append(f"## {category}")
        output.append("")
        output.append("---")
        output.append("")
        
        for rel_path, abs_path in files_list:
            output.append(f"### {rel_path}")
            output.append("")
            output.append(f"**Ruta:** `{rel_path}`")
            output.append("")
            
            try:
                with open(abs_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Determinar lenguaje para syntax highlighting
                if abs_path.endswith('.py'):
                    lang = 'python'
                elif abs_path.endswith('.sh'):
                    lang = 'bash'
                elif abs_path.endswith('.md'):
                    lang = 'markdown'
                elif abs_path.endswith(('.yml', '.yaml')):
                    lang = 'yaml'
                elif abs_path.endswith('.json'):
                    lang = 'json'
                else:
                    lang = 'text'
                
                output.append(f"```{lang}")
                output.append(content)
                output.append("```")
                output.append("")
                
                # Estadísticas
                lines = len(content.split('\n'))
                chars = len(content)
                output.append(f"*Líneas: {lines} | Caracteres: {chars}*")
                output.append("")
                
            except Exception as e:
                output.append(f"*Error leyendo archivo: {e}*")
                output.append("")
            
            output.append("---")
            output.append("")
            output.append("\\pagebreak")
            output.append("")
    
    # Footer
    output.append("---")
    output.append("")
    output.append("## 🎉 FIN DEL DOCUMENTO")
    output.append("")
    output.append("**Justicia y Café V2** - Sistema completo de gestión de cafetería con IA")
    output.append("")
    output.append("*Generado automáticamente por generate_code_pdf.py*")
    output.append("")
    
    return "\n".join(output)


def save_markdown(content: str, output_path: str):
    """Guarda el contenido Markdown."""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Markdown generado: {output_path}")


def convert_to_pdf(markdown_path: str, pdf_path: str):
    """
    Convierte Markdown a PDF usando pandoc.
    Requiere tener pandoc instalado.
    """
    import subprocess
    
    try:
        # Comando pandoc con opciones
        cmd = [
            'pandoc',
            markdown_path,
            '-o', pdf_path,
            '--pdf-engine=xelatex',
            '--toc',
            '--toc-depth=3',
            '-V', 'geometry:margin=2cm',
            '-V', 'fontsize=10pt',
            '-V', 'documentclass=article',
            '-V', 'colorlinks=true',
            '-V', 'linkcolor=blue',
            '--highlight-style=tango'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ PDF generado: {pdf_path}")
            return True
        else:
            print(f"❌ Error generando PDF: {result.stderr}")
            return False
            
    except FileNotFoundError:
        print("❌ Pandoc no está instalado.")
        print("📝 Instalar con: sudo apt-get install pandoc texlive-xetex")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def generate_simple_text_version(markdown_path: str, txt_path: str):
    """Genera versión de texto simple del documento."""
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remover marcadores de Markdown básicos
    simple = content.replace('```python', '').replace('```bash', '').replace('```', '')
    simple = simple.replace('\\pagebreak', '\n' + '='*80 + '\n')
    
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(simple)
    
    print(f"✅ Versión texto generada: {txt_path}")


def main():
    """Función principal."""
    print("="*80)
    print("GENERADOR DE DOCUMENTACIÓN COMPLETA")
    print("Justicia y Café V2")
    print("="*80)
    print()
    
    # Generar documento
    print("📝 Generando documento Markdown...")
    content = generate_markdown_document()
    
    # Guardar Markdown
    markdown_path = "/home/user/webapp/CODIGO_COMPLETO.md"
    save_markdown(content, markdown_path)
    
    # Intentar convertir a PDF
    print()
    print("📄 Intentando generar PDF...")
    pdf_path = "/home/user/webapp/CODIGO_COMPLETO.pdf"
    pdf_success = convert_to_pdf(markdown_path, pdf_path)
    
    # Generar versión texto
    print()
    print("📝 Generando versión de texto...")
    txt_path = "/home/user/webapp/CODIGO_COMPLETO.txt"
    generate_simple_text_version(markdown_path, txt_path)
    
    # Resumen
    print()
    print("="*80)
    print("✅ GENERACIÓN COMPLETADA")
    print("="*80)
    print()
    print("Archivos generados:")
    print(f"1. Markdown: {markdown_path}")
    if pdf_success:
        print(f"2. PDF: {pdf_path}")
    else:
        print("2. PDF: No se pudo generar (instalar pandoc)")
    print(f"3. Texto: {txt_path}")
    print()
    print("💡 Tip: Puedes leer cualquiera de estos archivos para ver todo el código.")
    print()
    
    # Estadísticas
    files = get_project_files()
    total_lines = 0
    total_chars = 0
    
    for _, abs_path in files:
        try:
            with open(abs_path, 'r', encoding='utf-8') as f:
                content = f.read()
                total_lines += len(content.split('\n'))
                total_chars += len(content)
        except:
            pass
    
    print("📊 Estadísticas del proyecto:")
    print(f"   - Archivos incluidos: {len(files)}")
    print(f"   - Líneas de código: {total_lines:,}")
    print(f"   - Caracteres totales: {total_chars:,}")
    print()


if __name__ == "__main__":
    main()
