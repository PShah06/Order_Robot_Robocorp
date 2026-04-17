from robocorp.tasks import task
from robocorp import browser

from RPA.HTTP import HTTP
from RPA.Excel.Files import Files
from RPA.PDF import PDF
from RPA.Tables import Tables
from pathlib import Path
from RPA.Archive import Archive

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(
        slowmo=100,
    )
    open_robot_order_website()
    #log_in()
    download_excel_file()
    #close_annoying_modal()
    fill_form_with_excel_data()
    archive_receipts()


def open_robot_order_website():
    """Navigates to the given URL"""
    browser.goto("https://robotsparebinindustries.com/#/robot-order")
    page = browser.page()
    
    ok_button = page.locator("button:has-text('OK')")
    ok_button.wait_for(state="visible", timeout=60000)
    ok_button.click()

def close_annoying_modal():
    """close modal"""
    
    page = browser.page()
    
    ok_button = page.locator("button:has-text('OK')")
    ok_button.wait_for(state="visible", timeout=60000)
    ok_button.click()


def fill_and_submit_sales_form(order_row):
    """Fills in the order data and click the 'Submit' button"""
    page = browser.page()
    page.select_option("#head", str(order_row["Head"]))
    bodyval="css=input[type='radio'][value='"+order_row["Body"]+"']"
    page.click(bodyval)
    
    page.fill(
    'input[placeholder="Enter the part number for the legs"]',
    str(order_row["Legs"])
    )

    page.fill("#address", order_row["Address"])
    
    while(True): 
        ok_button = page.locator("button:has-text('ORDER')")
        ok_button.wait_for(state="visible", timeout=60000)
        ok_button.click()
        order_id_locator_flag = page.locator("#receipt p.badge")
        order_id_locator_flag = page.locator("#receipt p.badge")
        if order_id_locator_flag.is_visible():
            break
            
        

    order_id_locator = page.locator("#receipt p.badge")
    order_id_locator.wait_for(state="visible", timeout=60000)
    order_id = order_id_locator.inner_text().strip()

    return order_id


def store_receipt_as_pdf(order_id):
    
    page = browser.page()

    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    pdf_path = output_dir / f"{order_id}.pdf"

    receipt_html = page.locator("#receipt").inner_html()

    pdf = PDF()
    pdf.html_to_pdf(receipt_html, str(pdf_path))

    return pdf_path


def screenshot_robot(order_number):
    """Take a screenshot of the page"""
    page = browser.page()
    
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    ss_path = output_dir / f"{order_number}.png"

    robot_html = page.locator("#robot-preview-image")
    robot_html.wait_for(state="visible")
    
    robot_html.screenshot(path=str(ss_path))
    return ss_path


def embed_screenshot_to_receipt(screenshot, pdf_file):  
    pdf = PDF()
    list_of_files = [
        screenshot
    ]
    pdf.add_files_to_pdf(
        files=list_of_files,
        target_document=pdf_file
    )  


def order_another_robot():
    page = browser.page()

    next_button = page.locator("button:has-text('ORDER ANOTHER ROBOT')")
    next_button.wait_for(state="visible", timeout=60000)
    next_button.click()


def download_excel_file():
    """Downloads excel file from the given URL"""
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True, verify=False)

def fill_form_with_excel_data():
    """Read data from excel and fill in the sales form"""
    
    tables = Tables()
    orders = tables.read_table_from_csv("orders.csv", header=True)


    for row in orders:
        order_id = fill_and_submit_sales_form(row)
        local_file= store_receipt_as_pdf(order_id)
        ss_path = screenshot_robot(order_id)
        embed_screenshot_to_receipt(ss_path, local_file)
        order_another_robot()
        close_annoying_modal()


def archive_receipts():
    lib = Archive()
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    path = output_dir / f"orders.zip"
    lib.archive_folder_with_zip('./output', path)

